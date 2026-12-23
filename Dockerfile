FROM python:3.13-slim
COPY pyproject.toml README.md LICENSE /src/
COPY src /src/src
# The pinned file is downloaded once, at build time, and refused unless its hash matches.
RUN pip install --no-cache-dir /src && rm -rf /src \
    && useradd --system --uid 10001 tariq && mkdir /data \
    && tariq --data /data fetch && chown -R 10001 /data
USER 10001
ENTRYPOINT ["tariq", "--data", "/data"]
CMD ["drops"]
