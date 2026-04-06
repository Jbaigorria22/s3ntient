# Imagen base oficial de AWS para Lambda con Python 3.11
# Esta imagen ya tiene el runtime de Lambda incluido
FROM public.ecr.aws/lambda/python:3.11

# Copiar las tres Lambdas
COPY auth_presign/ ${LAMBDA_TASK_ROOT}/auth_presign/
COPY proc_document/ ${LAMBDA_TASK_ROOT}/proc_document/
COPY query_handler/ ${LAMBDA_TASK_ROOT}/query_handler/

# Instalar dependencias Python
# PyPDF2 para parsear PDFs
# boto3 ya viene en la imagen base de Lambda pero lo fijamos a versión específica
RUN pip install --no-cache-dir \
    PyPDF2==3.0.1 \
    boto3==1.34.0 \
    botocore==1.34.0 \
    openai==1.14.0 \
    httpx==0.27.0
CMD ["auth_presign.handler.lambda_handler"]