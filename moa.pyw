from pathlib import Path
import sys,os,datetime as dt,json,time,uuid,ctypes,html,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine import *
from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *
TITLE='모아  ·  내 PC의 AI'
ROOT=HOME/'local'
ROOT.mkdir(exist_ok=True)
def text(s='',css=''):
    w=QLabel(s);w.setTextFormat(Qt.PlainText);w.setStyleSheet(css);return w
def button(s,fn,key='flat',tip=''):
    b=QPushButton(s);b.setObjectName(key);b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda checked=False:fn())
    if tip:b.setToolTip(tip)
    return b
def box(horizontal=False,pad=0,gap=0,name=''):
    host=QFrame();host.setObjectName(name)
    l=QHBoxLayout(host) if horizontal else QVBoxLayout(host)
    l.setContentsMargins(pad,pad,pad,pad);l.setSpacing(gap)
    return host,l
def row(gap=8):
    l=QHBoxLayout();l.setSpacing(gap);return l
def logo(n):
    pix=QPixmap(256,256);pix.fill(Qt.transparent)
    p=QPainter(pix);p.setRenderHint(QPainter.Antialiasing);p.setPen(Qt.NoPen)
    p.setBrush(QColor('#14594f'));p.drawRoundedRect(0,0,256,256,64,64)
    for angle,c in [(0,'#bce7c6'),(90,'#f8c679'),(180,'#72c3a8'),(270,'#fff4d8')]:
        p.save();p.translate(128,128);p.rotate(angle)
        path=QPainterPath(QPointF(-10,-10));path.cubicTo(-65,-6,-99,-27,-84,-84);path.cubicTo(-30,-91,-7,-61,-10,-10)
        p.fillPath(path,QColor(c));p.restore()
    p.end();return pix.scaled(n,n,Qt.KeepAspectRatio,Qt.SmoothTransformation)
class Editor(QPlainTextEdit):
    send=Signal();picked=Signal(object)
    def keyPressEvent(self,e):
        if e.key() in (Qt.Key_Return,Qt.Key_Enter) and not (e.modifiers() & Qt.ShiftModifier):
            self.send.emit();return
        super().keyPressEvent(e)
    def canInsertFromMimeData(self,m):return m.hasImage() or m.hasUrls() or super().canInsertFromMimeData(m)
    def insertFromMimeData(self,m):
        if m.hasUrls() and m.urls() and m.urls()[0].isLocalFile():
            self.picked.emit(m.urls()[0].toLocalFile());return
        if m.hasImage():self.picked.emit(QImage(m.imageData()));return
        super().insertFromMimeData(m)
class SafeBrowser(QTextBrowser):
    def loadResource(self,kind,url):return QByteArray()
class Reply(SafeBrowser):
    def __init__(self,s):
        super().__init__();self.setReadOnly(True);self.setOpenLinks(False);self.setOpenExternalLinks(False)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff);self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFrameStyle(QFrame.NoFrame);self.setStyleSheet('background:transparent; border:none;font-size:16px;')
        self.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        self.document().setDocumentMargin(1)
        self.document().documentLayout().documentSizeChanged.connect(lambda *_:self.fit())
        self.setPlainText(s)
    def fit(self):
        self.setFixedHeight(int(self.document().size().height())+8)
    def resizeEvent(self,e):
        super().resizeEvent(e);self.document().setTextWidth(self.viewport().width());self.fit()
    def wheelEvent(self,e):e.ignore()
    def finish(self,s):
        self.document().setMarkdown(re.sub(r'!\[([^\]]*)\]\([^)]*\)',r'[\1]',s),QTextDocument.MarkdownDialectGitHub|QTextDocument.MarkdownNoHTML)
        self.fit()
class Moa(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle(TITLE);self.setWindowIcon(QIcon(logo(128)))
        self.resize(1140,800);self.setMinimumSize(865,620)
        self.setAcceptDrops(True)
        self.engine=Engine();self.engine.ready.connect(self.connected);self.engine.token.connect(self.piece);self.engine.done.connect(self.finish);self.engine.attached.connect(self.attached)
        self.rows=[];self.path=None;self.dirty=False;self.att=None;self.busy=False;self.loading=False;self.personal=''
        self.ticker=QTimer(self);self.ticker.setInterval(95);self.ticker.timeout.connect(self.paintAnswer)
        self.setStyleSheet("""
        QWidget{font-family:'Malgun Gothic';font-size:14px;color:#203b36}
        QFrame#shell,QFrame#main,QFrame#chat,QStackedWidget,QScrollArea{background:#f8f9f6;border:none}
        QFrame#rail{background:#132f2e} QFrame#compose{background:white;border:1px solid #cad7d1;border-radius:19px}
        QPushButton{border:none;text-align:center;color:#18594e;font-weight:600;padding:8px 11px;border-radius:8px}
        QPushButton:hover{background:#e7efea} QPushButton:disabled{color:#91a49c}
        QPushButton#green{background:#146453;color:white;padding:10px 18px;border-radius:10px}
        QPushButton#green:hover{background:#0b4e40} QPushButton#green:disabled{background:#8bb9ad}
        QPushButton#new{background:#bde8cf;color:#173d33;border-radius:10px;padding:13px;font-size:15px}
        QPushButton#new:hover{background:#a4dbbb}
        QPushButton#side{color:#c5dcd5;text-align:left;padding:9px;}
        QPushButton#side:hover{background:#234442}
        QPushButton#tile{background:white;border:1px solid #dce5de;padding:15px 18px;text-align:left;border-radius:13px;font-size:15px}
        QPushButton#tile:hover{background:#eff8f1;border-color:#59a48e}
        QPushButton#muted{font-size:13px;color:#486f66;padding:6px 9px}
        QComboBox{background:#fff;border:1px solid #dae1dc;border-radius:9px;padding:8px 13px;min-width:235px;font-weight:600}
        QComboBox QAbstractItemView{background:white;selection-background-color:#dbf0e4;selection-color:#203b36;padding:7px}
        QPlainTextEdit#message{border:none;background:transparent;font-size:16px;selection-background-color:#b5decf;selection-color:#16372c}
        QListWidget{background:transparent;color:#dbe9e4;outline:0;border:none;padding:0}
        QListWidget::item{padding:9px 5px;border-radius:6px}
        QListWidget::item:selected,QListWidget::item:hover{background:#28504a;color:white}
        QScrollBar:vertical{background:transparent;width:9px}
        QScrollBar::handle:vertical{background:#adbfba;min-height:36px;border-radius:4px}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
        QLineEdit#find{background:#213f3e;color:white;border:1px solid #33504c;border-radius:8px;padding:8px}
        QToolTip{background:white;color:#223b33;border:1px solid #cbdcd2;padding:6px}
        """)
        root,h=box(True,name='shell');self.setCentralWidget(root)
        rail,v=box(pad=18,gap=10,name='rail');rail.setFixedWidth(232);h.addWidget(rail)
        b=row(12);icon=text();icon.setPixmap(logo(39));b.addWidget(icon);b.addWidget(text('모아','font-size:23px;font-weight:700;color:#f2faf6;'));b.addStretch()
        b.addWidget(text('LOCAL','color:#8fc9b0;font:700 11px Arial;letter-spacing:1px;'));v.addLayout(b)
        v.addSpacing(17);self.create=button('＋   새 대화',self.new,'new');v.addWidget(self.create)
        v.addSpacing(16);v.addWidget(text('  저장한 대화','font-size:13px;color:#a9c6bd;font-weight:600;'))
        self.filter=QLineEdit();self.filter.setObjectName('find');self.filter.setPlaceholderText('제목 찾기');self.filter.textChanged.connect(self.history);v.addWidget(self.filter)
        self.historyBox=QListWidget();self.historyBox.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.historyBox.itemClicked.connect(self.restore);v.addWidget(self.historyBox,1)
        self.remove=button('저장한 대화 삭제',self.forget,'side');v.addWidget(self.remove)
        v.addWidget(button('답변 스타일 설정',self.style_dialog,'side'))
        v.addWidget(button('사용 안내',self.help,'side'))
        self.connection=button('●   연결 확인 중',self.reconnect,'side');v.addWidget(self.connection)
        main,m=box(pad=0,gap=0,name='main');h.addWidget(main,1)
        top=row();top.setContentsMargins(24,17,22,15)
        self.combo=QComboBox()
        for k,n,_ in MODELS:self.combo.addItem(k+'    ·    '+n)
        self.combo.currentIndexChanged.connect(self.switch)
        top.addWidget(self.combo)
        self.adult=QPushButton('성인 주제')
        self.adult.setCheckable(True)
        self.adult.setCursor(Qt.PointingHandCursor)
        self.adult.setToolTip('이 대화의 답변 말투와 표현을 조정합니다. 새 대화나 저장된 대화를 열면 꺼집니다.')
        self.adult.setStyleSheet('QPushButton{border:1px solid #abc4ba;background:#fff;color:#385f53;padding:7px 10px;font-size:13px;} QPushButton:hover{background:#e5f0e9} QPushButton:checked{background:#18594e;color:white;border-color:#18594e}')
        self.adult.toggled.connect(self.adult_changed)
        top.addWidget(self.adult);top.addStretch()
        self.saveBtn=button('대화 저장',self.save,'flat','이 PC에 대화 본문 저장  ·  Ctrl+S')
        self.exportBtn=button('내보내기',self.export,'flat','텍스트 파일로 저장')
        top.addWidget(self.saveBtn);top.addWidget(self.exportBtn);m.addLayout(top)
        line=QFrame();line.setFixedHeight(1);line.setStyleSheet('background:#e3e9e3');m.addWidget(line)
        self.stack=QStackedWidget();m.addWidget(self.stack,1)
        welcome,layout=box();self.stack.addWidget(welcome);layout.addStretch(3)
        intro,k=box(gap=6);intro.setMaximumWidth(650);intro.setMinimumWidth(510)
        layout.addWidget(intro,0,Qt.AlignHCenter)
        badge=text();badge.setPixmap(logo(62));badge.setAlignment(Qt.AlignCenter);k.addWidget(badge);k.addSpacing(8)
        for s,st in [('무엇을 도와드릴까요?','font-size:30px;font-weight:700;'),('이 PC에서 바로 대화하고, 필요할 때만 기록을 저장하세요.','color:#5a736b;font-size:15px;')]:
            a=text(s,st);a.setAlignment(Qt.AlignCenter);k.addWidget(a)
        k.addSpacing(22)
        grid=QGridLayout();grid.setSpacing(11);k.addLayout(grid)
        for i,(cap,prompt) in enumerate([('문서 요약','첨부한 자료의 핵심과 놓치기 쉬운 부분을 구분해 간단히 요약해 주세요.'),('글 다듬기','아래 글을 뜻은 그대로 유지하고 자연스럽게 다듬어 주세요.\n\n'),('번역하기','아래 내용을 자연스러운 한국어로 번역해 주세요.\n\n'),('아이디어 정리','아래 메모를 주제별로 정리하고 다음에 할 일을 제안해 주세요.\n\n')]):
            tile=button(cap+'     ↗',lambda p=prompt,j=i:self.starter(p,j),'tile')
            tile.setMinimumWidth(230);grid.addWidget(tile,i//2,i%2)
        layout.addStretch(4)
        self.scroll=QScrollArea();self.scroll.setWidgetResizable(True);self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.stack.addWidget(self.scroll)
        self.chat,self.flow=box(pad=26,gap=15,name='chat');self.flow.setAlignment(Qt.AlignTop);self.scroll.setWidget(self.chat)
        self.notice=text('','color:#82613b;font-size:13px;padding:4px 27px;');self.notice.setWordWrap(True);self.notice.hide();m.addWidget(self.notice)
        lower=QVBoxLayout();lower.setContentsMargins(24,6,24,12);lower.setSpacing(7);m.addLayout(lower)
        self.card,c=box(pad=12,gap=4,name='compose');lower.addWidget(self.card)
        self.chip=button('',self.clearAtt,'flat','클릭하여 첨부 해제');c.addWidget(self.chip);self.chip.hide()
        self.entry=Editor();self.entry.setObjectName('message');self.entry.setPlaceholderText('메시지를 입력하거나 이미지와 문서를 놓으세요.')
        self.entry.setFixedHeight(63);self.entry.send.connect(self.send);self.entry.picked.connect(self.attach);c.addWidget(self.entry)
        tools=row(5);c.addLayout(tools)
        self.file=button('＋  파일 첨부',self.browse,'flat','이미지 · PDF · DOCX · HWPX · 텍스트');tools.addWidget(self.file)
        self.guide=text('Enter 전송    Shift+Enter 줄바꿈','color:#7a8a84;font-size:12px;');tools.addStretch();tools.addWidget(self.guide);tools.addSpacing(8)
        self.sendBtn=button('전송  ↑',self.send,'green');tools.addWidget(self.sendBtn)
        self.foot=text('','color:#60756d;font-size:12px;');self.foot.setAlignment(Qt.AlignCenter);lower.addWidget(self.foot)
        self.history();self.reconnect();self.sync();self.entry.setFocus()
        for key,fn in [('Ctrl+N',self.new),('Ctrl+S',self.save),('Ctrl+O',self.browse),('Escape',self.halt)]:
            a=QShortcut(QKeySequence(key),self);a.activated.connect(fn)
    def notify(self,s=''):
        self.notice.setText(s);self.notice.setVisible(bool(s))
    def sync(self):
        ok=not self.busy and not self.loading
        for b in [self.combo,self.adult,self.file,self.entry,self.historyBox,self.create,self.chip]:b.setEnabled(ok)
        self.sendBtn.setEnabled(not self.loading and (self.busy or self.engine.online))
        self.sendBtn.setText('중지  ■' if self.busy else '전송  ↑')
        for b in (self.saveBtn,self.exportBtn):b.setEnabled(ok and bool(self.rows))
        self.remove.setVisible(self.path is not None);self.remove.setEnabled(ok)
        self.stack.setCurrentIndex(1 if self.rows else 0)
        status='저장하지 않은 대화' if not self.path else ('저장하지 않은 변경 사항' if self.dirty else '이 PC에 저장됨')
        self.foot.setText(status+'     ·     첨부 원본 제외     ·     인터넷 검색 없음')
    def reconnect(self):
        if self.busy:return
        self.connection.setEnabled(False);self.connection.setText('●   연결 확인 중');self.engine.connect_local()
    def connected(self,ok,s):
        self.connection.setEnabled(True);self.connection.setText('●   '+s)
        self.connection.setStyleSheet('color:'+('#8cddba' if ok else '#f6bc82'))
        self.sync()
        if not ok:self.notify('Ollama를 찾지 못했습니다. 왼쪽 아래에서 다시 연결해 주세요.')
    def adult_changed(self,on):
        self.adult.setText('✓ 성인 주제' if on else '성인 주제')
        self.notify('이 대화에만 적용됩니다. 모델 자체의 제한은 남을 수 있습니다.' if on else '')
        self.entry.setFocus()
    def switch(self,i):
        self.notify(['','3.8은 더 많은 메모리를 씁니다. 첫 답변까지 1분 이상 걸릴 수 있습니다.','코드 도우미는 텍스트만 읽습니다.'][i])
    def style_dialog(self):
        v,ok=QInputDialog.getMultiLineText(self,'답변 스타일 설정','이 창에서만 적용할 말투와 형식을 적으세요. 예: 핵심 세 줄부터 정중하게 답하기',self.personal)
        if ok:self.personal=v.strip()[:550];self.notify('답변 스타일을 적용했습니다.' if self.personal else '기본 스타일로 돌아갔습니다.')
    def help(self):
        QMessageBox.information(self,'모아 사용 안내','빠른 대화는 일상 질문과 이미지, 깊이 있는 답변은 복잡한 글과 분석, 코드 도우미는 프로그램 작성에 적합합니다.\n\n파일을 끌어놓거나 Ctrl+V로 화면 캡처를 붙여넣으세요. 텍스트 PDF, DOCX, HWPX, TXT, MD, CSV, 코드 파일과 이미지 한 개를 지원합니다. 스캔은 한 페이지씩 이미지로 보내세요.\n\nCtrl+N 새 대화     Ctrl+S 저장     Ctrl+O 첨부\nEsc 답변 중지     Shift+Enter 줄바꿈\n\n대화는 저장 버튼을 누를 때만 이 PC에 일반 텍스트 형식으로 기록됩니다. 첨부 원본은 저장하지 않지만 답변에 인용한 내용은 남습니다. 저장한 대화에서 자료가 다시 필요하면 재첨부하세요.\n\n오래된 대화는 모델의 문맥 범위에 맞춰 제외됩니다. 실시간 검색이나 PC 제어는 하지 않습니다. 중요한 사실은 별도로 확인하세요.')
    def starter(self,s,i):
        if self.entry.toPlainText().strip():return self.entry.setFocus()
        self.entry.setPlainText(s);self.entry.moveCursor(QTextCursor.End);self.entry.setFocus()
        if i==0 and not self.att:self.browse()
    def browse(self):
        if self.busy or self.loading:return
        p,_=QFileDialog.getOpenFileName(self,'문서 또는 이미지 선택','','지원 파일 ('+' '.join('*'+e for e in sorted(DOCS|IMAGES))+')')
        if p:self.attach(p)
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls() and e.mimeData().urls()[0].isLocalFile():e.acceptProposedAction()
    def dropEvent(self,e):
        if e.mimeData().hasUrls():self.attach(e.mimeData().urls()[0].toLocalFile());e.acceptProposedAction()
    def attach(self,p):
        if self.busy or self.loading:return
        self.loading=True;self.sync();self.notify('첨부 파일을 읽고 있습니다…');self.engine.attach(p)
    def attached(self,obj,err):
        self.loading=False;self.sync();self.notify(err)
        if obj:
            self.att=obj
            info=('  ·  '+format(len(obj['text']),',')+'자') if 'text' in obj else ''
            self.chip.setText(obj['name'][:40]+info+'     ×');self.chip.show()
            if 'image' in obj and self.combo.currentIndex()==2:self.combo.setCurrentIndex(0);self.notify('이미지를 읽기 위해 빠른 대화로 전환했습니다.')
            if 'text' in obj and budget(obj['text'])>2450:self.notify('긴 문서입니다. 처리 범위를 넘으면 전송 전에 안내합니다.')
        self.entry.setFocus()
    def clearAtt(self):
        self.att=None;self.chip.hide();self.notify()
    def send(self):
        if self.busy:return self.halt()
        if self.loading or not self.engine.online:return
        q=self.entry.toPlainText().strip()
        if not q and self.att:q='이 이미지의 내용을 설명해 주세요.' if 'image' in self.att else '이 문서의 핵심 내용을 요약해 주세요.'
        if not q:return
        i=self.combo.currentIndex()
        try:data,kept=payload(i,self.rows,q,self.att,self.personal,self.adult.isChecked())
        except ValueError as exc:self.notify(str(exc));return
        r=dict(q=q,a='',model=i,att=self.att)
        self.rows.append(r);self.dirty=True;self.busy=True;self.clearAtt();self.entry.clear();self.sync()
        if kept<len(self.rows)-1:self.notify(f'이번 답변에는 최근 대화 {kept}개와 현재 질문이 사용됩니다.')
        if hasattr(self,'actions') and len(self.rows)>1:
            prev=self.actions.layout()
            if prev.count()>2:prev.itemAt(1).widget().hide()
        self.paintRow(r,True);self.start=time.monotonic();self.painted=0;self.ticker.start()
        self.engine.run(data);self.bottom()
    def halt(self):
        if self.busy:
            self.engine.cancel();self.sendBtn.setText('중지 중');self.sendBtn.setEnabled(False)
    def piece(self,s):self.rows[-1]['a']+=s
    def bottom(self):
        sc=self.scroll.verticalScrollBar()
        QTimer.singleShot(30,lambda:sc.setValue(sc.maximum()))
    def paintAnswer(self):
        if not self.busy:return
        q=self.rows[-1]['a'];sc=self.scroll.verticalScrollBar();near=sc.maximum()-sc.value()<100
        if not q:
            self.reply.setPlainText(f'모델을 준비하고 있습니다…  {int(time.monotonic()-self.start)}초')
        elif self.painted!=len(q):
            self.reply.setPlainText(q);self.painted=len(q)
        if near:self.bottom()
    def finish(self,error,note):
        self.ticker.stop();r=self.rows[-1];r['error']=error;r['partial']=bool(error)
        if not r['a'] and not error:r['error']='답변이 비어 있습니다. 다시 시도해 주세요.'
        self.busy=False
        self.reply.finish(r['a'] or r['error']);self.sync()
        self.actions.show();self.entry.setFocus()
        if note or r['error']:self.notify(note or r['error'])
        if self.scroll.verticalScrollBar().maximum()-self.scroll.verticalScrollBar().value()<120:self.bottom()
    def copy(self,r):
        QApplication.clipboard().setText(r['a']);self.notify('답변을 복사했습니다.')
    def retry(self,r):
        if self.busy or self.loading:return
        if r.get('wasfile') and not r.get('att'):
            self.notify('이전 첨부 원본이 없어 자동으로 재전송하지 않습니다. 다시 첨부해 주세요.');return
        if self.entry.toPlainText().strip() or self.att:self.notify('작성 중인 메시지나 첨부를 먼저 정리해 주세요.');return
        if not self.rows or r is not self.rows[-1]:return
        try:payload(self.combo.currentIndex(),self.rows[:-1],r['q'],r.get('att'),self.personal,self.adult.isChecked())
        except ValueError as exc:self.notify(str(exc));return
        self.rows.pop();self.redraw();self.entry.setPlainText(r['q'])
        if r.get('att'):self.attached(r['att'],'')
        self.send()
    def paintRow(self,r,last):
        group,g=box(gap=8)
        q=Reply(r['q'])
        q.setStyleSheet('background:#e4f0e8;color:#1d433a;border:none;border-radius:14px;font-size:16px;')
        q.document().setDocumentMargin(12)
        q.setFixedWidth(min(518,max(90,max(q.fontMetrics().horizontalAdvance(t) for t in r['q'].split('\n'))+46)))
        q.document().setTextWidth(q.width());q.fit()
        if r.get('att') or r.get('wasfile'):
            g.addWidget(text(r['att']['name'] if r.get('att') else '이전에 첨부한 자료  ·  원본 미저장','font-size:12px;color:#64766c'),0,Qt.AlignRight)
        g.addWidget(q,0,Qt.AlignRight);g.addSpacing(6)
        cap=row(9);ico=text();ico.setPixmap(logo(27));cap.addWidget(ico)
        cap.addWidget(text('모아','font-size:15px;font-weight:700;'));cap.addWidget(text(MODELS[r['model']][1],'color:#6b8279;font-size:12px;'));cap.addStretch();g.addLayout(cap)
        self.reply=Reply('');g.addWidget(self.reply)
        if not (self.busy and last):self.reply.finish(r['a'] or r.get('error',''))
        self.actions,ac=box(True,gap=4)
        ac.addWidget(button('답변 복사',lambda:self.copy(r),'muted'))
        if last:ac.addWidget(button('다시 답변',lambda:self.retry(r),'muted'))
        ac.addStretch();g.addWidget(self.actions)
        self.actions.setVisible(not(self.busy and last));self.flow.addWidget(group)
    def redraw(self):
        while self.flow.count():
            w=self.flow.takeAt(0).widget();w.setParent(None);w.deleteLater()
        for i,r in enumerate(self.rows):self.paintRow(r,i==len(self.rows)-1)
        self.sync();self.bottom()
    def history(self,*a):
        self.historyBox.clear();term=self.filter.text().lower()
        for p in sorted(ROOT.glob('*.json'),key=lambda p:-p.stat().st_mtime):
            try:d=json.loads(p.read_text(encoding='utf8'));title=d['title']
            except Exception:continue
            if term and term not in title.lower():continue
            it=QListWidgetItem(title);it.setData(Qt.UserRole,str(p));it.setToolTip(title);self.historyBox.addItem(it)
            if p==self.path:self.historyBox.setCurrentItem(it)
        if self.historyBox.count()==0:
            it=QListWidgetItem('검색 결과 없음' if term else '저장한 대화가 없습니다');it.setFlags(Qt.NoItemFlags);it.setForeground(QColor('#a0b7b1'));self.historyBox.addItem(it)
    def save(self):
        if not self.rows or self.busy:return False
        p=self.path or ROOT/(uuid.uuid4().hex+'.json')
        title=' '.join(self.rows[0]['q'].split())[:50]
        if not self.path:
            title,ok=QInputDialog.getText(self,'이 PC에 대화 저장','제목을 입력하세요. 질문과 답변이 평문으로 저장됩니다.',text=title)
            if not ok or not title.strip():return False
        else:title=self.savedTitle
        serial=[dict(q=r['q'],a=r['a'],model=r['model'],wasfile=bool(r.get('att') or r.get('wasfile')),partial=r.get('partial',False),error=r.get('error','')) for r in self.rows]
        try:
            t=p.with_suffix('.tmp');t.write_text(json.dumps(dict(title=title,rows=serial),ensure_ascii=False,indent=2),encoding='utf8');os.replace(t,p)
        except OSError:self.notify('저장에 실패했습니다. 디스크를 확인해 주세요.');return False
        self.path=p;self.savedTitle=title;self.dirty=False;self.filter.clear();self.history();self.sync();self.notify('대화 본문을 이 PC에 저장했습니다.');return True
    def export(self):
        if not self.rows or self.busy:return
        p,_=QFileDialog.getSaveFileName(self,'본문 내보내기','모아 대화.txt','텍스트 파일 (*.txt)')
        if p:
            try:Path(p).write_text('\n\n'.join('나\n'+r['q']+'\n\n모아\n'+r['a'] for r in self.rows),encoding='utf-8-sig')
            except OSError:self.notify('파일을 저장하지 못했습니다.');return
            self.notify('대화 본문을 내보냈습니다.')
    def discard(self):
        if self.busy or self.loading:return False
        if not (self.dirty or self.entry.toPlainText() or self.att):return True
        return QMessageBox.question(self,'대화 확인','저장하지 않은 대화와 작성 중인 내용을 닫을까요?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes
    def reset(self):
        self.adult.setChecked(False)
        self.path=None;self.rows=[];self.dirty=False;self.entry.clear();self.clearAtt();self.redraw();self.historyBox.clearSelection();self.entry.setFocus()
    def new(self):
        if self.discard():self.reset()
    def restore(self,it):
        name=it.data(Qt.UserRole)
        if not name or Path(name)==self.path:return
        if not self.discard():self.history();return
        try:
            d=json.loads(Path(name).read_text(encoding='utf8'))
            if not d['rows'] or not all(isinstance(r['q'],str) and isinstance(r['a'],str) and r['model'] in (0,1,2) for r in d['rows']):raise ValueError()
        except Exception:self.notify('저장된 대화를 불러오지 못했습니다.');return
        self.reset();self.path=Path(name);self.savedTitle=d['title'];self.rows=d['rows']
        self.combo.setCurrentIndex(self.rows[-1]['model']);self.redraw();self.history()
        if any(r.get('wasfile') for r in self.rows):self.notify('원본 파일을 다시 참조하려면 재첨부해 주세요.')
    def forget(self):
        if not self.path or self.busy:return
        if QMessageBox.question(self,'저장한 대화 삭제',f'저장한 “{self.savedTitle}” 파일을 삭제할까요? 현재 화면의 대화는 유지됩니다.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
            try:self.path.unlink()
            except OSError:self.notify('저장 파일을 삭제하지 못했습니다.');return
            self.path=None;self.dirty=True;self.history();self.sync();self.notify('저장한 파일을 삭제했습니다.')
    def closeEvent(self,e):
        if self.busy or self.loading:
            if QMessageBox.question(self,'모아 종료','진행 중인 작업을 멈추고 저장하지 않은 대화를 닫을까요?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:e.ignore();return
            self.engine.cancel()
        elif not self.discard():e.ignore();return
        e.accept()
if __name__=='__main__':
    u=ctypes.windll.user32
    existing=u.FindWindowW(None,TITLE)
    if existing and '--preview' not in sys.argv:
        u.ShowWindow(existing,9);u.SetForegroundWindow(existing);sys.exit(0)
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Moa.Local.Assistant')
    app=QApplication(sys.argv);app.setStyle('Fusion')
    tr=QTranslator()
    if tr.load('qtbase_ko',QLibraryInfo.path(QLibraryInfo.TranslationsPath)):app.installTranslator(tr)
    win=Moa();win.show()
    if '--preview' in sys.argv:
        logo(256).save(str(HOME/'Moa.ico'),'ICO')
        QTimer.singleShot(900,lambda:win.grab().save(str(HOME/'preview.png')))
        QTimer.singleShot(1300,app.quit)
    sys.exit(app.exec())
