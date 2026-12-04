# Usa a imagem oficial do Airflow como base
FROM apache/airflow:3.2.2

# Muda temporariamente para o usuário root para instalar pacotes no Linux do container
USER root

# Atualiza a lista de pacotes e instala o Java (OpenJDK 17)
RUN apt-get update && \
    apt-get install -y default-jre && \
    apt-get clean

# Volta para o usuário padrão do Airflow por segurança
USER airflow