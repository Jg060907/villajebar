import sqlite3

# Caminho do banco de dados
DB_PATH = 'villaje.db'

# Conexão
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# ----------------------------
# TABELA: USUÁRIOS
# ----------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    senha_hash TEXT NOT NULL,
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
);
""")

# ----------------------------
# TABELA: SHOWS
# ----------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS shows (
    id_show INTEGER PRIMARY KEY AUTOINCREMENT,
    data_show DATE NOT NULL,
    artista TEXT NOT NULL,
    descricao TEXT,
    imagem_url TEXT,
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
);
""")

# ----------------------------
# TABELA: RESERVAS
# ----------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS reservas (
    id_reserva INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_cliente TEXT NOT NULL,
    telefone TEXT NOT NULL,
    data_reserva DATE NOT NULL,
    quantidade_pessoas INTEGER NOT NULL,
    observacao TEXT,
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
);
""")

# Salvar e fechar conexão
conn.commit()
conn.close()

print("✅ Banco de dados 'villaje.db' criado com sucesso!")
