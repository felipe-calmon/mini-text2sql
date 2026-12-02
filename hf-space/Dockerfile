# Dockerfile do Space no Hugging Face: baixa o código do GitHub e sobe o site.
# A chave fica no segredo GEMINI_API_KEY do Space (Settings > Variables and secrets).
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /home/user
ADD --chown=user https://api.github.com/repos/felipe-calmon/mini-text2sql/git/refs/heads/main versao.json
RUN git clone --depth 1 https://github.com/felipe-calmon/mini-text2sql.git app
WORKDIR /home/user/app
RUN pip install --no-cache-dir --user -r requirements.txt
EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860", "--proxy-headers", "--forwarded-allow-ips", "*"]
