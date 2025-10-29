FROM python:3
WORKDIR /usr/src/app
COPY . .

RUN apt update
RUN apt install -y ffmpeg
RUN pip install --no-cache-dir --upgrade pip pynacl && \
    pip install --no-cache-dir matplotlib numpy discord pyyaml pandas dill && \
    pip install --no-cache-dir asyncio pytz logger google-api-python-client google-auth-httplib2 google-auth-oauthlib apportionment markdownify

CMD ["Nomitron.py"]
ENTRYPOINT ["python3"]
