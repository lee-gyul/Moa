# 모아 · Moa

Windows에서 Ollama와 함께 쓰는 개인용 채팅 앱입니다. 텍스트와 이미지, 문서를 첨부해 질문하고 선택한 대화를 이 컴퓨터에 저장합니다.

## 실행

Windows 64비트와 Python 3.14에서 작업했습니다. 프로젝트 폴더에서 PowerShell로 실행합니다.

```powershell
py -3.14 -m venv env
.\env\Scripts\python.exe -m pip install -r requirements.txt
.\env\Scripts\pythonw.exe moa.pyw
```

Ollama가 127.0.0.1의 11434 포트에서 실행 중이면 그 서버를 사용합니다. 서버가 꺼져 있을 때 상위 폴더의 `Ollama/ollama.exe`를 발견하면 상위 폴더의 `Models`를 모델 디렉터리로 사용해 시작할 수 있습니다. 앱에서 선택한 모델은 별도로 준비하세요. 모델 이름은 `engine.py`의 MODELS를 참고하세요.

- `moa.pyw`에 채팅 UI와 기록 관리가 있습니다.
- `engine.py`와 `extract.py`에서 로컬 추론과 첨부 자료 처리를 담당합니다.
- `verify.py`는 테스트용 대화로 확인합니다. 실제 모델을 호출하고 테스트 화면을 파일로 저장하므로 로컬 환경에서만 실행하세요.

대화 기록은 `local/`에 저장됩니다. 저장소에는 모델, 개인 대화, 첨부 파일, 실행 환경이 포함되지 않습니다.
