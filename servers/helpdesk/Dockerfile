FROM python:3.12-slim
RUN pip install --no-cache-dir "fastmcp==2.14.7"
WORKDIR /app
COPY server.py /app/server.py
COPY data /app/data
ENV HELPDESK_DATA=/app/data HELPDESK_STATE=/state PORT=9000
EXPOSE 9000
CMD ["python", "server.py"]
