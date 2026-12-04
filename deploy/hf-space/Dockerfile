# Backend image for a Hugging Face Docker Space (public URL https://<user>-<space>.hf.space).
# The deploy workflow copies this file and the code into the Space; see deploy/README.md.
FROM python:3.11-slim
RUN useradd -m -u 1000 user
WORKDIR /srv
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend backend
COPY config config
COPY scripts/catalogue_io.py scripts/catalogue_io.py
COPY data/guidelines data/guidelines
COPY data/conversion_tables data/conversion_tables
COPY data/programmes data/programmes
COPY data/catalogue data/catalogue
ENV SCHOLARFIT_DB=/srv/data/scholarfit.db PYTHONUNBUFFERED=1
# build the catalogue database from the exported criteria (no model calls)
RUN python scripts/catalogue_io.py import && mkdir -p /srv/runs && chown -R user:user /srv
USER user
WORKDIR /srv/backend
EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
