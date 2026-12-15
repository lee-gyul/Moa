import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from engine import read_doc
try:sys.stdout.buffer.write(read_doc(sys.argv[1]).encode())
except ValueError as e:sys.stderr.buffer.write(str(e).encode());raise SystemExit(1)
except Exception:sys.stderr.buffer.write('문서 내용을 읽지 못했습니다. 손상된 파일인지 확인해 주세요.'.encode());raise SystemExit(1)
