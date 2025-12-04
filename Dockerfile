FROM pytorch/pytorch:2.1.0-cuda12.1-cudnn8-runtime

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential git python3-dev && \
    rm -rf /var/lib/apt/lists/*

COPY . /app

RUN pip install --no-cache-dir \
    django==5.0 \
    rdflib==7.0.0 \
    owlrl==6.0.2 \
    pillow \
    scikit-learn \
    numpy==1.26.4 \
    transformers==4.36.2 \
    accelerate==0.25.0


EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
