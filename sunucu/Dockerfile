FROM python:3.12-slim
WORKDIR /uygulama

RUN useradd --create-home --shell /bin/bash uygulamaci \
    && chown uygulamaci:uygulamaci /uygulama

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=uygulamaci:uygulamaci app/ app/

RUN mkdir -p veri \
    && chown uygulamaci:uygulamaci veri

USER uygulamaci
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]