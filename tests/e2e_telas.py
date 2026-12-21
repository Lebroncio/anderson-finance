"""Teste de interface do Anderson Finance (Playwright).

Cria dados de exemplo para um usuário, percorre as telas, adiciona, edita e
apaga uma transação pela interface e salva prints em docs/.
Pré-requisitos: os mesmos de tests/ataques.py.
"""
import json
import os
import subprocess
import uuid
from datetime import date

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("APP_URL", "http://localhost:3002")
USERS_FILE = os.environ.get("CLERK_MOCK_USERS_FILE", "/tmp/clerk-mock-users.json")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
USER = "anderson"


def sql(query):
    return subprocess.run(
        ["psql", "-U", "postgres", "-h", "localhost", "-d", "finance", "-tAc", query],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def seed():
    sql(f"delete from \"Transaction\" where \"userId\"='{USER}'")
    hoje = date.today()
    exemplos = [
        ("Salário", "DEPOSIT", 6500, "SALARY", "BANK_TRANSFER", 5),
        ("Freela: site institucional", "DEPOSIT", 1800, "OTHER", "PIX", 12),
        ("Aluguel", "EXPENSE", 1600, "HOUSING", "BANK_SLIP", 6),
        ("Supermercado", "EXPENSE", 742.35, "FOOD", "DEBIT_CARD", 8),
        ("Restaurante", "EXPENSE", 168.9, "FOOD", "CREDIT_CARD", 14),
        ("Combustível", "EXPENSE", 310, "TRANSPORTATION", "CREDIT_CARD", 9),
        ("Internet e luz", "EXPENSE", 289.4, "UTILITY", "PIX", 10),
        ("Faculdade (ADS)", "EXPENSE", 349, "EDUCATION", "BANK_SLIP", 10),
        ("Cinema", "EXPENSE", 64, "ENTERTAINMENT", "PIX", 13),
        ("Farmácia", "EXPENSE", 92.5, "HEALTH", "DEBIT_CARD", 15),
        ("Tesouro Selic", "INVESTMENT", 900, "OTHER", "BANK_TRANSFER", 7),
        ("CDB", "INVESTMENT", 500, "OTHER", "BANK_TRANSFER", 16),
    ]
    for nome, tipo, valor, cat, metodo, dia in exemplos:
        d = hoje.replace(day=min(dia, hoje.day))
        sql(
            "insert into \"Transaction\" (id,name,type,amount,category,\"paymentMethod\",date,\"createdAt\",\"updatedAt\",\"userId\") "
            f"values ('{uuid.uuid4()}','{nome}','{tipo}',{valor},'{cat}','{metodo}','{d}',now(),now(),'{USER}')"
        )
    try:
        users = json.load(open(USERS_FILE))
    except FileNotFoundError:
        users = {}
    users[USER] = {"firstName": "Anderson", "publicMetadata": {"subscriptionPlan": "premium"}}
    json.dump(users, open(USERS_FILE, "w"))


def main():
    seed()
    os.makedirs(DOCS, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="pt-BR")
        page = ctx.new_page()

        # 1. Login (sem usuário): mostra a tela de boas-vindas
        page.goto(BASE + "/")
        expect(page).to_have_url(BASE + "/login")
        expect(page.get_by_text("Bem-vindo")).to_be_visible()
        page.screenshot(path=f"{DOCS}/01-login.png")

        # 2. "Loga" como o usuário de teste
        ctx.add_cookies([{"name": "e2e_user", "value": USER, "url": BASE}])
        page.goto(BASE + "/")
        expect(page).to_have_url(f"{BASE}/?month={date.today():%m}")
        expect(page.get_by_text("Saldo")).to_be_visible()
        expect(page.get_by_text("Aluguel").first).to_be_visible()
        page.wait_for_timeout(800)
        page.screenshot(path=f"{DOCS}/02-dashboard.png")

        # 3. Relatório de IA
        page.get_by_role("button", name="Relatório IA").click()
        page.get_by_role("button", name="Gerar relatório").click()
        expect(page.get_by_text("Relatório do mês")).to_be_visible(timeout=20000)
        page.screenshot(path=f"{DOCS}/03-relatorio-ia.png")
        page.keyboard.press("Escape")

        # 4. Transações: adicionar pela interface
        page.goto(BASE + "/transactions")
        expect(page.get_by_role("heading", name="Transações")).to_be_visible()
        page.get_by_role("button", name="Adicionar transação").click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_placeholder("Digite o nome...").fill("Curso de AWS")
        dialog.get_by_placeholder("Digite o valor...").fill("197")
        dialog.get_by_role("combobox").nth(1).click()
        page.get_by_role("option", name="Educação").click()
        dialog.get_by_role("combobox").nth(2).click()
        page.get_by_role("option", name="Pix").click()
        page.screenshot(path=f"{DOCS}/04-nova-transacao.png")
        dialog.get_by_role("button", name="Adicionar").click()
        expect(page.get_by_text("Transação salva com sucesso!")).to_be_visible()
        expect(page.get_by_role("cell", name="Curso de AWS")).to_be_visible()
        assert sql(f"select amount from \"Transaction\" where \"userId\"='{USER}' and name='Curso de AWS'") == "197.00"
        page.wait_for_timeout(600)
        page.screenshot(path=f"{DOCS}/05-transacoes.png")

        # 5. Editar a transação criada
        linha = page.get_by_role("row").filter(has_text="Curso de AWS")
        linha.get_by_role("button").first.click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_placeholder("Digite o nome...").fill("Curso de AWS Security")
        dialog.get_by_role("button", name="Atualizar").click()
        expect(page.get_by_role("cell", name="Curso de AWS Security")).to_be_visible()

        # 6. Apagar a transação
        linha = page.get_by_role("row").filter(has_text="Curso de AWS Security")
        linha.get_by_role("button").last.click()
        page.get_by_role("alertdialog").get_by_role("button", name="Continuar").click()
        expect(page.get_by_text("Transação deletada com sucesso!")).to_be_visible()
        assert sql(f"select count(*) from \"Transaction\" where \"userId\"='{USER}' and name like 'Curso de AWS%'") == "0"

        # 7. Assinatura
        page.goto(BASE + "/subscription")
        expect(page.get_by_text("Plano Premium")).to_be_visible()
        page.wait_for_timeout(500)
        page.screenshot(path=f"{DOCS}/06-assinatura.png")

        browser.close()
    print("Teste de interface OK: telas, criar, editar e apagar transação.")


if __name__ == "__main__":
    main()
