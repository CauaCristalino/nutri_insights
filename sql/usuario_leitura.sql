-- Usuário usado pelo agente de IA (src/AI_agent.py).
-- Só consegue ler a tabela alimentos: mesmo que um SQL malicioso passasse pelas
-- outras camadas, o próprio MySQL recusaria qualquer escrita.
-- Troque a senha e coloque estas credenciais em DB_USER e DB_PASSWORD no .env do agente.

CREATE USER IF NOT EXISTS 'nutri_agente'@'localhost' IDENTIFIED BY 'troque_esta_senha';
GRANT SELECT ON nutriinsights.alimentos TO 'nutri_agente'@'localhost';
FLUSH PRIVILEGES;
