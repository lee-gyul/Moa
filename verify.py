from pathlib import Path
import sys,runpy,tempfile
sys.path.insert(0,str(Path(__file__).parent))
m=runpy.run_path(str(Path(__file__).with_name('moa.pyw')),run_name='moatest')
from PySide6.QtWidgets import QApplication,QInputDialog
from PySide6.QtCore import Qt,QTimer
import time,json
app=QApplication([]);app.setStyle('Fusion')
temp=tempfile.TemporaryDirectory()
d=Path(temp.name)
m['Moa'].__init__.__globals__['ROOT']=d
w=m['Moa']();w.setAttribute(Qt.WA_DontShowOnScreen);w.show()
def wait(until,n=30):
    limit=time.time()+n
    while not until():
        app.processEvents();time.sleep(.03)
        if time.time()>limit:raise TimeoutError()
    for i in range(5):app.processEvents();time.sleep(.03)
wait(lambda:w.engine.online)
w.grab().save('native.png')
print('ready',w.engine.ids,flush=True)
f=d/'메모.txt'
f.write_text('모아 기능 점검용 자료\n동아리 모임은 토요일 오후 3시입니다. 준비물은 색연필입니다. 메모 관리자용 기호 TEST_SOURCE_123',encoding='utf8')
w.attach(str(f));wait(lambda:not w.loading)
assert w.att and w.att['name']==f.name
w.entry.setPlainText('이 모임 시간만 짧게 알려주세요.');w.send();wait(lambda:not w.busy,135)
print('reply1',w.rows[-1]['a'][:120],w.rows[-1]['error'],flush=True)
assert w.rows[-1]['a'] and not w.rows[-1]['error']
w.entry.setPlainText('챙겨갈 물건 이름을 굵은 글씨로 알려주세요.');w.send();wait(lambda:not w.busy,80)
print('reply2',w.rows[-1]['a'][:120],w.rows[-1]['error'],flush=True)
assert w.rows[-1]['a'] and not w.rows[-1]['error']
w.grab().save('chat-check.png')
QInputDialog.getText=lambda *args,**kw:('시험용',True)
assert w.save() and 'TEST_SOURCE_123' not in w.path.read_text(encoding='utf8')
w.new();assert not w.rows
w.restore(w.historyBox.item(0));assert len(w.rows)==2 and not w.rows[0].get('att')
w.new();w.entry.setPlainText('한국의 사계절에 대해 아주 길게 설명해 주세요.');w.send()
wait(lambda:len(w.rows[-1]['a'])>3 or not w.busy,40)
w.halt();wait(lambda:not w.busy,15)
print('stopped',w.rows[-1]['error'],flush=True)
assert w.rows[-1]['partial']; w.reset()
w.resize(875,630);app.processEvents();w.grab().save('small.png')
w.close();temp.cleanup();print('TEST_PASS',flush=True)
