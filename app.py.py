import os
import sqlite3
import smtplib
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, request, jsonify, render_template_string, redirect, url_for, send_from_directory

# Configurações de Produção baseadas no ambiente da Nuvem
SMTP_SERVER = os.environ.get("SMTP_SERVER", "://gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
EMAIL_REMETENTE = os.environ.get("EMAIL_REMETENTE", "seu_email@gmail.com")
EMAIL_SENHA = os.environ.get("EMAIL_SENHA", "sua_senha_de_app")

app = Flask(__name__)
# Em servidores cloud, usamos a pasta /tmp para uploads temporários ou persistência local em disco montado
UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", "certificados_pdf")
DB_NAME = os.environ.get("DATABASE_URL", "controle_rh_sst.db")

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS colaboradores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT,
            whatsapp TEXT,
            data_admissao TEXT,
            venc_experiencia TEXT,
            venc_aso TEXT,
            venc_folga TEXT,
            venc_ferias TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS treinamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            colaborador_id INTEGER,
            nr_tipo TEXT,
            data_vencimento TEXT,
            certificado_path TEXT,
            FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
        )
    ''')
    conn.commit()
    conn.close()

init_db()

def enviar_email_alerta(destinatario, nome_colaborador, nr_tipo, data_venc):
    if EMAIL_REMETENTE == "seu_email@gmail.com":
        return False
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_REMETENTE
        msg['To'] = destinatario
        msg['Subject'] = f"⚠️ ALERTA: Reciclagem de {nr_tipo}"

        corpo = f"""
        <html>
        <body>
            <h2>Aviso de Segurança do Trabalho</h2>
            <p>O treinamento da <strong>{nr_tipo}</strong> do colaborador <strong>{nome_colaborador}</strong> está próximo do vencimento.</p>
            <p>📅 <strong>Data de Vencimento:</strong> {data_venc}</p>
        </body>
        </html>
        """
        msg.attach(MIMEText(corpo, 'html'))
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_REMETENTE, EMAIL_SENHA)
        server.sendmail(EMAIL_REMETENTE, destinatario, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print(f"Erro SMTP: {e}")
        return False

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <title>SST & RH Cloud Command Center</title>
    <script src="https://tailwindcss.com"></script>
</head>
<body class="bg-gray-900 text-gray-100 min-h-screen p-8">
    <div class="max-w-7xl mx-auto">
        <header class="flex justify-between items-center mb-8 border-b border-gray-800 pb-4">
            <div>
                <h1 class="text-3xl font-extrabold text-blue-500 tracking-tight">SST & RH Command Center</h1>
                <p class="text-sm text-gray-400 mt-1">Servidor em Nuvem Ativo</p>
            </div>
            <button onclick="verificarAlertas()" class="bg-amber-600 hover:bg-amber-500 px-5 py-2.5 rounded-lg font-semibold text-sm transition shadow-lg">
                🔔 Disparar Alertas de E-mail (30 dias)
            </button>
        </header>

        <!-- Formulário -->
        <div class="bg-gray-800 p-6 rounded-xl border border-gray-700 shadow-2xl mb-8">
            <h2 class="text-xl font-bold mb-4 text-gray-200">➕ Cadastrar Funcionário e Registro Inicial</h2>
            <form action="/api/cadastro" method="POST" enctype="multipart/form-data" class="grid grid-cols-1 md:grid-cols-4 gap-4">
                <input type="text" name="nome" placeholder="Nome Completo" required class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:outline-none">
                <input type="email" name="email" placeholder="E-mail" required class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:outline-none">
                <input type="text" name="whatsapp" placeholder="WhatsApp (Ex: 5511999999999)" required class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:outline-none">
                <input type="date" name="data_admissao" required class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:outline-none">
                
                <div class="border-t border-gray-700 col-span-1 md:col-span-4 my-2"></div>
                
                <select name="nr_tipo" class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:outline-none">
                    <option value="NR 06">NR 06 - EPI</option>
                    <option value="NR 12">NR 12 - Máquinas</option>
                    <option value="NR 18">NR 18 - Construção</option>
                    <option value="NR 18 Sinaleiro">NR 18 - Sinaleiro</option>
                    <option value="NR 18 PEMT">NR 18 - PEMT</option>
                    <option value="NR 20">NR 20 - Inflamáveis</option>
                    <option value="NR 34">NR 34 - Trabalho a Quente</option>
                    <option value="NR 35">NR 35 - Trabalho em Altura</option>
                </select>
                <input type="date" name="venc_nr" required class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:outline-none">
                <div class="flex items-center md:col-span-2 bg-gray-700/50 p-1.5 border border-gray-600 rounded">
                    <input type="file" name="certificado" accept=".pdf" required class="text-sm text-gray-400 file:bg-blue-600 file:text-white file:border-0 file:py-1.5 file:px-3 file:rounded cursor-pointer">
                </div>
                
                <button type="submit" class="md:col-span-4 bg-blue-600 hover:bg-blue-500 text-white font-bold py-3 rounded-lg transition shadow-lg">
                    Salvar Dados na Nuvem
                </button>
            </form>
        </div>

        <!-- Tabela -->
        <div class="bg-gray-800 rounded-xl border border-gray-700 shadow-2xl overflow-hidden">
            <div class="p-6 border-b border-gray-700">
                <h2 class="text-xl font-bold text-gray-200">📋 Matriz Geral de Controle</h2>
            </div>
            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse">
                    <thead>
                        <tr class="bg-gray-700/50 text-gray-300 text-xs uppercase font-semibold">
                            <th class="p-4 border-b border-gray-700">Colaborador</th>
                            <th class="p-4 border-b border-gray-700">Admissão</th>
                            <th class="p-4 border-b border-gray-700">Exp.</th>
                            <th class="p-4 border-b border-gray-700">ASO</th>
                            <th class="p-4 border-b border-gray-700">Férias</th>
                            <th class="p-4 border-b border-gray-700">NR Ativa</th>
                            <th class="p-4 border-b border-gray-700">Venc. NR</th>
                            <th class="p-4 border-b border-gray-700 text-center">Ações</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-gray-700 text-sm">
                        {% for row in dados %}
                        <tr class="hover:bg-gray-700/30 transition">
                            <td class="p-4 font-medium text-white">
                                <div>{{ row.nome }}</div>
                                <div class="text-xs text-gray-400">📧 {{ row.email }}</div>
                                <div class="text-xs text-gray-400">📱 {{ row.whatsapp }}</div>
                            </td>
                            <td class="p-4 text-gray-300">{{ row.data_admissao }}</td>
                            <td class="p-4 text-gray-300">{{ row.venc_experiencia }}</td>
                            <td class="p-4 text-gray-300">{{ row.venc_aso }}</td>
                            <td class="p-4 text-gray-300">{{ row.venc_ferias }}</td>
                            <td class="p-4 font-semibold text-blue-400">{{ row.nr_tipo }}</td>
                            <td class="p-4 font-semibold {% if row.dias_restantes <= 0 %}text-red-400{% elif row.dias_restantes <= 30 %}text-amber-400{% else %}text-green-400{% endif %}">
                                {{ row.data_vencimento }}
                            </td>
                            <td class="p-4 text-center space-y-1">
                                <a href="/certificados/{{ row.certificado_path }}" target="_blank" class="block bg-gray-700 text-red-400 text-xs py-1 rounded font-medium">📄 PDF</a>
                                <a href="https://wa.me{{ row.whatsapp }}?text=Aviso%20de%20vencimento%20da%20{{ row.nr_tipo }}" target="_blank" class="block bg-emerald-600 text-white text-xs py-1 rounded font-medium">💬 Whats</a>
                            </td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    <script>
        function verificarAlertas() {
            fetch('/api/cron/alertas').then(() => alert("Varredura de e-mails concluída!"));
        }
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        SELECT c.nome, c.email, c.whatsapp, c.data_admissao, c.venc_experiencia, c.venc_aso, c.venc_ferias,
