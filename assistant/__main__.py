"""Local web application and reproducible offline evaluation CLI."""
import argparse
import json
import os
import threading
from contextlib import closing
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from assistant.engine import answer_question
from assistant.store import add_document,connect,documents,log_query

ROOT=Path(__file__).resolve().parent.parent


def load_demo(db):
    for path in sorted((ROOT/"data/procedures").glob("*.md")):
        add_document(db,path.stem.replace("_"," ").title(),path.read_text(encoding="utf-8"))


def main():
    parser=argparse.ArgumentParser(description="Financial Procedures Assistant — local portfolio demo")
    parser.add_argument("--db",default="procedures.db")
    commands=parser.add_subparsers(dest="command",required=True)
    serve=commands.add_parser("serve")
    serve.add_argument("--demo",action="store_true")
    serve.add_argument("--port",type=int,default=8001)
    commands.add_parser("evaluate")
    args=parser.parse_args()
    if args.command=="evaluate":
        from assistant.evaluate import evaluate
        result=evaluate()
        print(json.dumps(result,indent=2))
        raise SystemExit(0 if result["passed"]==result["total"] else 1)
    with closing(connect(args.db)) as db:
        if args.demo:
            load_demo(db)
    mutation_lock=threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def reply(self,value,status=200,html=False):
            body=(value if html else json.dumps(value)).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type",("text/html" if html else "application/json")+"; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers();self.wfile.write(body)
        def do_GET(self):
            path=urlparse(self.path).path
            if path=="/":
                return self.reply((ROOT/"assistant/dashboard.html").read_text(encoding="utf-8"),html=True)
            if path=="/api/documents":
                with closing(connect(args.db)) as db:
                    docs=documents(db)
                return self.reply({"documents":[{k:d[k] for k in ("id","title","sha256","created_at")} for d in docs],"llm_configured":bool(os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL"))})
            self.reply({"error":"Not found"},404)
        def do_POST(self):
            host=f"127.0.0.1:{args.port}"
            if self.headers.get("Host")!=host or self.headers.get("Origin") not in (None,"http://"+host):
                return self.reply({"error":"Untrusted origin or host"},403)
            if self.headers.get("Content-Type","").split(";")[0]!="application/json":
                return self.reply({"error":"Expected application/json"},415)
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=600000:
                    return self.reply({"error":"Request too large or empty"},413)
                data=json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(data,dict):
                    raise ValueError("Expected an object")
                path=urlparse(self.path).path
                if path=="/api/documents":
                    with mutation_lock,closing(connect(args.db)) as db:
                        result=add_document(db,data["title"],data["content"])
                    return self.reply(result)
                if path=="/api/ask":
                    mode=data.get("mode","evidence")
                    if mode=="llm" and data.get("cloud_consent") is not True:
                        return self.reply({"error":"Explicit cloud consent is required"},400)
                    with closing(connect(args.db)) as db:
                        docs=documents(db)
                    result=answer_question(docs,data["question"],mode)
                    with mutation_lock,closing(connect(args.db)) as db:
                        result["query_id"]=log_query(db,data["question"],mode,result)
                    return self.reply(result)
                self.reply({"error":"Not found"},404)
            except (ValueError,KeyError,TypeError,UnicodeError):
                self.reply({"error":"Invalid request. Check field types, question length and document size."},400)

    print(f"Open http://127.0.0.1:{args.port} | Ctrl+C to stop",flush=True)
    server=ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__=="__main__":
    main()
