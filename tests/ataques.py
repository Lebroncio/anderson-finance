"""Testes de ataque do Anderson Finance (rodam contra o app local).

Pré-requisitos: build com CLERK_MOCK=1, `next start -p 3002`,
tests/fake_openai.py na porta 4010 e o banco "finance" acessível.
Cada teste imprime VULNERÁVEL ou BLOQUEADO.
"""
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
import uuid
import hmac
import hashlib

BASE = os.environ.get("APP_URL", "http://localhost:3002")
DB = os.environ.get("PSQL_DB", "finance")
USERS_FILE = os.environ.get("CLERK_MOCK_USERS_FILE", "/tmp/clerk-mock-users.json")
WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "whsec_teste_local")
ROOT = os.environ.get("APP_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RUN = uuid.uuid4().hex[:6]
VITIMA = f"user_vitima_{RUN}"
ATACANTE = f"user_atacante_{RUN}"
resultados = []


def sql(query):
    out = subprocess.run(
        ["psql", "-U", "postgres", "-h", "localhost", "-d", DB, "-tAc", query],
        capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


def action_ids():
    """Descobre o id de cada server action a partir do build."""
    ids = {}
    manifest = json.load(open(os.path.join(ROOT, ".next/server/server-reference-manifest.json")))
    for aid, info in manifest["node"].items():
        if info.get("exportedName"):  # Next 15+
            ids[info["exportedName"]] = aid
    if ids:
        return ids
    # Next 14: o nome só aparece nos bundles das páginas
    for dirpath, _, files in os.walk(os.path.join(ROOT, ".next/server/app")):
        for f in files:
            if f.endswith(".js"):
                txt = open(os.path.join(dirpath, f), encoding="utf8").read()
                for aid, name in re.findall(r'"?([0-9a-f]{40})"?:\(\)=>Promise\.resolve\(\)\.then\([^)]*\)\)\.then\(\w+=>\w+\.(\w+)\)', txt):
                    ids[name] = aid
    return ids


def call_action(name, args, user=None, page="/"):
    headers = {
        "Next-Action": ACTIONS[name],
        "Content-Type": "text/plain;charset=UTF-8",
        "Accept": "text/x-component",
    }
    if user:
        headers["Cookie"] = f"e2e_user={user}"
    req = urllib.request.Request(BASE + page, data=json.dumps(args).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def set_plan(user, plan):
    try:
        users = json.load(open(USERS_FILE))
    except FileNotFoundError:
        users = {}
    users[user] = {"publicMetadata": {"subscriptionPlan": plan} if plan else {}}
    json.dump(users, open(USERS_FILE, "w"))


def plan_of(user):
    try:
        return json.load(open(USERS_FILE)).get(user, {}).get("publicMetadata", {}).get("subscriptionPlan")
    except FileNotFoundError:
        return None


def nova_transacao(user, name, amount, created_at="now()", date="now()"):
    tid = str(uuid.uuid4())
    sql(
        "insert into \"Transaction\" (id,name,type,amount,category,\"paymentMethod\",date,\"createdAt\",\"updatedAt\",\"userId\") "
        f"values ('{tid}','{name}','EXPENSE',{amount},'FOOD','PIX',{date},{created_at},now(),'{user}')"
    )
    return tid


def registra(nome, vulneravel, detalhe):
    status = "VULNERÁVEL" if vulneravel else "BLOQUEADO"
    resultados.append((nome, status, detalhe))
    print(f"[{status}] {nome}: {detalhe}")


def payload(**extra):
    base = {
        "name": "Compra",
        "amount": 10,
        "type": "EXPENSE",
        "category": "FOOD",
        "paymentMethod": "PIX",
        "date": "$D" + time.strftime("%Y-%m-%dT12:00:00.000Z"),
    }
    base.update(extra)
    return base


ACTIONS = action_ids()
for need in ("upsertTransaction", "deleteTransaction", "generateAiReport"):
    assert need in ACTIONS, f"action {need} não encontrada: {ACTIONS}"

# 1) Apagar transação de outro usuário (sem nem estar logado)
tid = nova_transacao(VITIMA, "Aluguel da vitima", 1500)
call_action("deleteTransaction", [{"transactionId": tid}], user=None, page="/transactions")
existe = sql(f"select count(*) from \"Transaction\" where id='{tid}'") == "1"
registra("1. Apagar transação de outro usuário sem login", not existe,
         "transação da vítima foi apagada" if not existe else "transação da vítima continua lá")

# 2) Editar transação de outro usuário pelo id
tid = nova_transacao(VITIMA, "Salario da vitima", 5000)
call_action("upsertTransaction", [payload(id=tid, name="alterado pelo atacante", amount=1)], user=ATACANTE)
dono, nome = sql(f"select \"userId\"||'|'||name from \"Transaction\" where id='{tid}'").split("|")
alterada = nome == "alterado pelo atacante" or dono != VITIMA
registra("2. Editar transação de outro usuário", alterada,
         f"dono agora={dono}, nome={nome!r}" if alterada else "transação da vítima intacta")

# 3) Burlar o limite de 10 transações/mês do plano grátis chamando a action direto
set_plan(ATACANTE, None)
for i in range(10):
    nova_transacao(ATACANTE, f"Gasto {i}", 1)
antes = int(sql(f"select count(*) from \"Transaction\" where \"userId\"='{ATACANTE}'"))
call_action("upsertTransaction", [payload(name="11a transacao")], user=ATACANTE)
depois = int(sql(f"select count(*) from \"Transaction\" where \"userId\"='{ATACANTE}'"))
registra("3. Passar do limite do plano grátis", depois > antes,
         f"{antes} -> {depois} transações no mês")

# 4) Mass assignment: mandar createdAt no passado para não contar no limite do mês
atacante2 = ATACANTE + "_b"
set_plan(atacante2, None)
call_action("upsertTransaction", [payload(name="retroativa", createdAt="$D2020-01-01T00:00:00.000Z")], user=atacante2)
criado = sql(f"select to_char(\"createdAt\",'YYYY') from \"Transaction\" where \"userId\"='{atacante2}' and name='retroativa'")
registra("4. Forjar createdAt (campo extra no payload)", criado == "2020",
         f"createdAt gravado em {criado}" if criado else "campo extra ignorado/recusado")

# 5) Relatório de IA vazando transações de outros usuários
set_plan(ATACANTE, "premium")
mes = time.strftime("%m")
# uma no mês atual e outra no mesmo mês de 2024 (o código original fixa o ano em 2024)
nova_transacao(VITIMA, "Segredo da vitima", 777.77)
nova_transacao(VITIMA, "Segredo antigo", 777.77, date=f"'2024-{mes}-15'")
PROMPTS_LOG = os.environ.get("PROMPTS_LOG", "/tmp/fake_openai_prompts.log")
inicio_prompts = os.path.getsize(PROMPTS_LOG) if os.path.exists(PROMPTS_LOG) else 0
status, body = call_action("generateAiReport", [{"month": mes}], user=ATACANTE)
prompt_enviado = open(PROMPTS_LOG, encoding="utf8").read()[inicio_prompts:] if os.path.exists(PROMPTS_LOG) else ""
assert prompt_enviado, "o app não chamou a IA (servidor falso não recebeu nada)"
vazou = "777.77" in prompt_enviado
registra("5. Relatório de IA com dados de outro usuário", vazou,
         "o prompt enviado à IA tinha a transação da vítima" if vazou else "só dados do próprio usuário")

# 6) Relatório de IA sem plano premium
set_plan(atacante2, None)
status, body = call_action("generateAiReport", [{"month": mes}], user=atacante2)
gerou = any(t in body for t in ("Relatório de Finanças", "Relatório do mês"))
registra("6. Relatório de IA sem plano premium", gerou,
         "relatório gerado" if gerou else "recusado")

# 7) Webhook do Stripe com assinatura falsa dando premium
gratis = f"user_gratis_{RUN}"
set_plan(gratis, None)
evento = json.dumps({
    "id": "evt_fake", "object": "event", "type": "invoice.paid",
    "data": {"object": {"customer": "cus_x", "subscription": "sub_x",
                        "subscription_details": {"metadata": {"clerk_user_id": gratis}}}},
})
ts = str(int(time.time()))
assinatura_falsa = hmac.new(b"segredo_errado", f"{ts}.{evento}".encode(), hashlib.sha256).hexdigest()
req = urllib.request.Request(BASE + "/api/webhooks/stripe", data=evento.encode(),
                             headers={"Content-Type": "application/json", "stripe-signature": f"t={ts},v1={assinatura_falsa}"})
try:
    code = urllib.request.urlopen(req, timeout=30).status
except urllib.error.HTTPError as e:
    code = e.code
registra("7. Webhook com assinatura falsa", plan_of(gratis) == "premium",
         f"HTTP {code}, plano={plan_of(gratis)}")

# 8) Valor absurdo (estoura o Decimal(10,2) do banco)
# Server actions respondem 500 para qualquer erro; o que importa é QUEM recusou:
# o banco (estouro numérico, erro não tratado) ou a validação do app.
LOG = os.environ.get("APP_LOG", "/tmp/finance.log")
inicio = os.path.getsize(LOG)
call_action("upsertTransaction", [payload(name="gigante", amount=1e12)], user=ATACANTE + "_c")
time.sleep(1)
novo_log = open(LOG, encoding="utf8", errors="ignore").read()[inicio:]
estourou = "overflow" in novo_log.lower() or "PrismaClient" in novo_log
registra("8. Valor acima do limite do banco", estourou,
         "erro do banco (numeric overflow)" if estourou else "recusado na validação, antes do banco")

print()
vuln = sum(1 for r in resultados if r[1] == "VULNERÁVEL")
print(f"Resultado: {vuln} vulneráveis, {len(resultados) - vuln} bloqueados")
