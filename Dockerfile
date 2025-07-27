# 1. 베이스 이미지로 공식 Python 3.12-slim 사용
FROM python:3.12-slim

# 2. 작업 디렉토리 설정 및 환경 변수 설정
WORKDIR /app
ENV PYTHONUNBUFFERED=1

# 3. 의존성 파일 복사 및 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. 프로젝트 코드 전체 복사
COPY . .

# 5. Cloud Run이 사용할 포트 노출
EXPOSE 8080

# 6. uvicorn 서버 실행
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]