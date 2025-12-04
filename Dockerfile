FROM public.ecr.aws/lambda/python:3.12

COPY . ${LAMBDA_TASK_ROOT}

# Install the function's dependencies
RUN pip install uv 
RUN uv pip install --system -r ${LAMBDA_TASK_ROOT}/pyproject.toml

# Set the CMD to your handler
CMD [ "main.handler" ]