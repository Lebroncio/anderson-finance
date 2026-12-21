"""Servidor falso da OpenAI, só para os testes locais.

Responde ao /v1/chat/completions com um relatório curto de exemplo e grava
cada prompt recebido em PROMPTS_LOG. Assim o teste de ataque consegue ver
quais transações o app mandou para a IA.
Uso: python3 tests/fake_openai.py 4010
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer


PROMPTS_LOG = os.environ.get("PROMPTS_LOG", "/tmp/fake_openai_prompts.log")

RELATORIO = """### Relatório do mês (exemplo gerado no teste local)

- **Maior gasto:** moradia, seguida de alimentação.
- **Investimentos:** você guardou parte da renda este mês, continue assim.
- **Dica:** defina um teto para entretenimento e acompanhe semanalmente.

*Este texto vem de um servidor falso usado nos testes; com a chave da OpenAI o relatório é gerado pelo ChatGPT.*"""


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt = "\n".join(m["content"] for m in body["messages"])
        with open(PROMPTS_LOG, "a", encoding="utf8") as log:
            log.write(prompt + "\n=====\n")
        resp = {
            "id": "fake",
            "object": "chat.completion",
            "created": 0,
            "model": body.get("model", "fake"),
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {"role": "assistant", "content": RELATORIO},
                }
            ],
        }
        data = json.dumps(resp).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


HTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
