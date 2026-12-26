import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import queue,threading,time,sys
from core import *
from guide import GUIDE
nav='#152839'; ink='#172f40'; gray='#536b7b'; teal='#096f67'; pale='#e3f3ed'; bg='#f1f5f7'; white='#ffffff'; gold='#ebbf74'
def font(n,b=False):return ('Microsoft YaHei UI',-n,'bold' if b else 'normal')
def frame(p,color=white,**kw):return tk.Frame(p,bg=color,**kw)
def label(p,s,n=14,c=ink,b=False,**kw):return tk.Label(p,text=s,font=font(n,b),bg=p['bg'],fg=c,anchor='w',**kw)
def btn(p,s,fn,primary=False):
    return tk.Button(p,text=s,command=fn,font=font(14,True),bg=teal if primary else '#e6edf1',fg=white if primary else ink,activebackground='#c6e5df',activeforeground=ink,relief='flat',bd=0,padx=16,pady=8,cursor='hand2')
def bar(p,h=1):frame(p,'#e3eaee',height=h).pack(fill='x')
def textview(p,s):
    box=frame(p);box.pack(fill='both',expand=True,pady=(10,0))
    t=tk.Text(box,wrap='word',font=font(14),fg=ink,bg=white,relief='flat',padx=16,pady=12,spacing3=5,width=1,height=1)
    v=ttk.Scrollbar(box,command=t.yview);v.pack(side='right',fill='y');t.config(yscrollcommand=v.set)
    t.insert('end',s);t.config(state='disabled');t.pack(fill='both',expand=True);return t
def detail(title,s):
    top=tk.Toplevel();top.title(title);top.geometry('720x460');top.config(bg=bg);textview(top,s)
def help_button(parent, title, status=''):
    return tk.Button(parent,text='>详细',font=font(14,True),bg=parent['bg'],fg=teal,
                     activebackground=pale,activeforeground=teal,cursor='hand2',
                     relief='flat',bd=0,padx=10,pady=6,command=lambda:show_help(parent,title,status))

def show_help(parent,title,status=''):
    owner=parent.winfo_toplevel()
    top=tk.Toplevel(owner)
    top.title(title+' · 功能详情')
    top.transient(owner)
    top.config(bg=bg)
    w=min(724,top.winfo_screenwidth()-42)
    h=min(630,top.winfo_screenheight()-105)
    x=max(0,min(top.winfo_screenwidth()-w-12,owner.winfo_rootx()+(owner.winfo_width()-w)//2))
    y=max(0,min(top.winfo_screenheight()-h-76,owner.winfo_rooty()+(owner.winfo_height()-h)//2))
    top.geometry(f'{w}x{h}+{x}+{y}')
    top.minsize(min(w,470),min(h,320))
    head=frame(top,nav);head.pack(fill='x')
    label(head,title,21,white,True).pack(side='left',padx=22,pady=16)
    label(head,'IMPERIVM   /   1.1',13,gold,True).pack(side='right',padx=24)
    foot=frame(top,bg);foot.pack(side='bottom',fill='x',padx=20,pady=12)
    btn(foot,'关闭',top.destroy,True).pack(side='right')
    label(foot,'按 Esc 关闭    ·    可选中文字复制',13,gray).pack(side='left')
    body=frame(top,bg);body.pack(fill='both',expand=True,padx=18)
    t=textview(body,'')
    t.config(state='normal',wrap='char',padx=20,pady=12,font=font(15),spacing2=4)
    t.tag_configure('h',font=font(16,True),foreground=teal,spacing1=10,spacing3=5)
    t.tag_configure('p',foreground=ink,spacing3=7)
    t.tag_configure('state',background=pale,foreground=teal,spacing1=6,spacing3=7)
    full_status = status if len(status)>105 else ''
    if full_status:
        status='  ·  '.join(line.split(': ',1)[0] for line in status.splitlines())+'（文件列表见下方）'
    if status:
        t.insert('end','当前检测结果\n','h')
        t.insert('end',status.strip()+'\n','state')
    for heading,paragraph in GUIDE[title]:
        t.insert('end',heading+'\n','h')
        t.insert('end',paragraph+'\n','p')
    if full_status:
        t.insert('end','检测明细\n','h')
        t.insert('end',full_status.replace(', ', '\n'),'p')
    t.config(state='disabled')
    t.yview_moveto(0)
    top.bind('<Escape>',lambda event:top.destroy())
    t.focus_set()
    return top

class App(tk.Tk):
    pages=['修复与增强','日志诊断','性能监测','资源编辑','备份还原']
    def __init__(self,path=None):
        super().__init__()
        self.title('Imperivm Plus   /   罗马大战役 HD');self.geometry('1060x740');self.minsize(950,680);self.configure(bg=bg)
        self.q=queue.Queue();self.busy=False;self.data=None;self.page=0;self.mon=False;self.points=[];self.session=0
        self.r=Path(path or ((OUT/'path.txt').read_text('utf8') if (OUT/'path.txt').exists() else plus.DEFAULT)).resolve()
        if hasattr(sys,'_MEIPASS'):self.iconbitmap(str(Path(sys._MEIPASS)/'logo.ico'))
        side=frame(self,nav,width=192);side.pack(side='left',fill='y');side.pack_propagate(False)
        emblem=tk.Canvas(side,width=54,height=58,bg=nav,highlightthickness=0);emblem.pack(anchor='w',padx=21,pady=(28,6))
        emblem.create_polygon(3,4,50,4,50,30,43,43,27,53,10,43,3,30,outline=gold,fill='#243d4c',width=2)
        emblem.create_text(27,25,text='IV',font=('Georgia',-24,'bold'),fill=gold)
        label(side,'IMPERIVM',22,white,True).pack(anchor='w',padx=21)
        label(side,'PLUS    /    HD',13,gold,True).pack(anchor='w',padx=22,pady=(0,34))
        self.links=[]
        for i,s in enumerate(self.pages):
            w=tk.Button(side,text=f'  0{i+1}     {s}',anchor='w',font=font(15,True),relief='flat',bd=0,pady=14,activebackground='#274757',activeforeground=white,cursor='hand2',command=lambda i=i:self.show(i))
            w.pack(fill='x',padx=10,pady=2);self.links.append(w)
        label(side,'本地工具    /    v1.1',13,'#b0c4d1').pack(side='bottom',pady=24)
        main=frame(self,bg);main.pack(fill='both',expand=True,padx=26,pady=19)
        row=frame(main,bg);row.pack(fill='x')
        self.heading=label(row,'',25,ink,True);self.heading.pack(side='left')
        self.helpbar=frame(row,bg);self.helpbar.pack(side='left',padx=12)
        btn(row,'重新检测',self.refresh,True).pack(side='right')
        btn(row,'选择目录',self.choose).pack(side='right',padx=9)
        self.path=label(main,'',13,gray);self.path.pack(fill='x',pady=(4,8))
        self.status=label(main,'',13,gray);self.status.pack(side='bottom',fill='x',pady=(10,0))
        self.body=frame(main,bg);self.body.pack(fill='both',expand=True)
        self.after(80,self.pump);self.protocol('WM_DELETE_WINDOW',self.close);self.refresh()
    def close(self):
        if self.busy:return self.say('请等待当前操作结束。')
        self.destroy()
    def say(self,s):self.status.config(text=s.replace('\n',' ')[:98])
    def choose(self):
        if self.busy or self.mon:return self.say('请先停止监测或等待操作完成。')
        d=filedialog.askdirectory(title='选择包含 gbr.exe 的游戏目录')
        if d:
            try:ctx(Path(d))
            except Exception as ex:return messagebox.showerror('目录无效',str(ex))
            self.r=Path(d).resolve();OUT.mkdir(parents=True,exist_ok=True);(OUT/'path.txt').write_text(str(self.r),'utf8')
            self.data=None;self.points=[];self.refresh()
    def job(self,fn,done):
        if self.busy:return
        self.busy=True;self.say('正在处理，请稍候…')
        def worker():
            try:self.q.put((done,fn(),None))
            except Exception as ex:self.q.put((done,None,str(ex)))
        threading.Thread(target=worker,daemon=True).start()
    def pump(self):
        try:
            while True:
                fn,res,err=self.q.get_nowait()
                if isinstance(fn,int):
                    if fn==self.session and self.mon:self.update_sample(res,err)
                    continue
                self.busy=False
                if err:
                    self.say('操作未完成，请检查提示。');messagebox.showerror('未完成',err)
                    if self.data:
                        self.data=None;self.refresh()
                else:fn(res)
        except queue.Empty:pass
        finally:self.after(100,self.pump)
    def refresh(self):
        if self.busy:return
        self.path.config(text=str(self.r));self.show(self.page)
        self.job(lambda:scan(self.r),self.loaded)
    def loaded(self,data):
        self.data=data;self.show(self.page);self.say('检测完成   ·   '+time.strftime('%H:%M:%S')+'     '+plus.KNOWN.get(data['key'],'未知游戏版本')+'     |     修复备份 '+str(len(data['backups']))+' 份')
    def show(self,i):
        self.page=i;self.heading.config(text=self.pages[i])
        for w in self.helpbar.winfo_children():w.destroy()
        if i:help_button(self.helpbar,self.pages[i]).pack()
        for j,w in enumerate(self.links):w.config(bg='#294858' if i==j else nav,fg=gold if i==j else '#d8e3eb')
        for w in self.body.winfo_children():w.destroy()
        if not self.data:
            label(self.body,'正在检查游戏文件，请确认上方安装目录。',15,gray).pack(pady=80);return
        [self.home,self.logs,self.monitor,self.paks,self.restore][i]()
    def action(self,op,arg=None,msg=None):
        if self.busy:return
        if self.mon and msg:return self.say('操作前请先停止监测并退出游戏。')
        if msg and not messagebox.askyesno('确认操作',msg+'\n\n目标目录\n'+str(self.r),default='no'):return
        def done(s):
            self.say('操作完成');detail('操作结果',s)
            if msg:self.refresh()
        self.job(lambda:run(self.r,op,arg),done)
    def home(self):
        d=self.data;on=d['on']
        enabled,original,status=d['dpi']
        panel=frame(self.body,'#e5eff8');panel.pack(fill='x',pady=(0,5))
        prompt=('取消当前用户为 gbr.exe 设置的应用程序 DPI 替代，包括手动启用的设置。' if enabled else '为当前用户设置 gbr.exe 的高 DPI 缩放由应用程序执行。')
        button=btn(panel,'关闭 DPI 修复' if enabled else '启用 DPI 修复',lambda:self.action('dpi',(original,not enabled),prompt+'\n不更改桌面分辨率、缩放比例或其他兼容性选项。'),True)
        button.pack(side='right',padx=(5,18))
        if enabled is None:button.config(state='disabled')
        help_button(panel,'高 DPI 缩放修复',status).pack(side='right')
        label(panel,'高 DPI 缩放修复     '+('需检查' if enabled is None else status),17,ink,True).pack(anchor='w',padx=16,pady=(7,0))
        label(panel,'适用于 4K 下启动报错、画面裁切或降至 640×480。' if enabled is not None else '请点击「>详细」查看当前设置及处理方法。',13,gray).pack(anchor='w',padx=16,pady=(0,5))
        top=frame(self.body,'#dcefe9');top.pack(fill='x',pady=(0,5))
        b=btn(top,'还原 4GB' if on else '启用 4GB',lambda:self.action('laa',not on,'将恢复启用前的 gbr.exe。' if on else '退出游戏后，备份 gbr.exe 并开启大地址支持。稳定性需实战验证。'),True)
        b.pack(side='right',padx=(5,18))
        if d['key'] not in plus.KNOWN or (on and not (self.r/'ImperivmPlus_Backup'/(d['key']+'.bak')).exists()):b.config(state='disabled')
        info=('已启用' if on else '未启用')+'  ·  '+plus.KNOWN.get(d['key'],'未识别的版本')
        if b['state']=='disabled':info+='  ·  版本未知或缺少对应备份，已禁止写入'
        help_button(top,'4GB 大地址支持',info).pack(side='right')
        label(top,'4GB 大地址支持     '+('已启用' if on else '未启用'),18,teal,True).pack(anchor='w',padx=16,pady=(7,0))
        label(top,'独立备份游戏程序，可单独还原。' if b['state']!='disabled' else '版本未知或缺少对应备份，已禁止写入。',13,gray).pack(anchor='w',padx=16,pady=(0,5))
        foot=frame(self.body,bg);foot.pack(fill='x',side='bottom',pady=(5,0))
        vs=[]
        def apply():
            ids=[i for i,v in enumerate(vs) if v.get()]
            if ids:self.action('apply',ids,'将备份原文件，并应用以下项目：\n'+'\n'.join(names[i] for i in ids))
        go=btn(foot,'应用所选',apply,True);go.pack(side='right')
        def count(*_):
            n=sum(v.get() for v in vs);go.config(text=f'应用所选  ({n})',bg=teal if n else '#dae4e9',disabledforeground=gray,state='normal' if n else 'disabled')
        ok=sum(s=='ok' for s,t in d['rows'])
        label(foot,f'{ok} / 5  组通过文件检查     ·     点击「>详细」查看作用和还原方法',13,gray).pack(side='left',pady=7)
        for i,(s,t) in enumerate(d['rows']):
            if i in (0,3):label(self.body,'稳定性修复' if i==0 else '玩法调整    /    可选',14,gray,True).pack(anchor='w',pady=(2,2))
            row=frame(self.body);row.pack(fill='both',expand=True);bar(self.body)
            v=tk.BooleanVar(value=False);vs.append(v);v.trace_add('write',count)
            cb=tk.Checkbutton(row,variable=v,bg=white,activebackground=white,highlightthickness=0,state='normal' if s=='todo' else 'disabled')
            if s=='todo':cb.pack(side='left',padx=(13,8))
            else:label(row,'✓' if s=='ok' else '·',18,teal if s=='ok' else gray,True,width=2).pack(side='left',padx=(13,8))
            desc=frame(row);desc.pack(side='left',anchor='center')
            label(desc,names[i],15,ink,True).pack(anchor='w');label(desc,notes[i],13,gray).pack(anchor='w')
            txt,col={'ok':('已通过',teal),'todo':('可应用','#955400'),'na':('不可用',gray),'warn':('需确认','#a83d24')}.get(s,('查看',gray))
            help_button(row,names[i],txt+'  ·  '+t).pack(side='right',padx=(4,12))
            tk.Button(row,text=txt,font=font(13,True),bg=pale if s=='ok' else bg,fg=col,bd=0,padx=12,pady=5,cursor='hand2',command=lambda i=i,t=t,txt=txt:show_help(self,names[i],txt+'  ·  '+t)).pack(side='right',padx=4)
        count()
    def logs(self):
        def save():
            dest=filedialog.asksaveasfilename(initialfile='Imperivm诊断.txt',defaultextension='.txt')
            if dest:Path(dest).write_text(self.data['log'],'utf-8-sig');self.say('诊断已导出')
        row=frame(self.body,bg);row.pack(fill='x')
        btn(row,'导出报告',save,True).pack(side='right')
        label(row,'历史异常按文件统计，日志行数不代表崩溃次数。',14,gray).pack(side='left')
        textview(self.body,self.data['log'])
    def monitor(self):
        row=frame(self.body,bg);row.pack(fill='x')
        btn(row,'停止监测' if self.mon else '开始监测',self.toggle,True).pack(side='right')
        btn(row,'打开记录目录',lambda:self.open(OUT,True)).pack(side='right',padx=9)
        self.ms=label(row,'',14,teal,True);self.ms.pack(side='left')
        cards=frame(self.body,bg);cards.pack(fill='x',pady=15);self.nums=[]
        for j,s in enumerate(['私有内存 / MiB','工作集 / MiB','虚拟空间 / MiB','句柄数']):
            cards.columnconfigure(j,weight=1,uniform='n')
            card=frame(cards);card.grid(row=0,column=j,sticky='ew',padx=(0,6 if j<3 else 0))
            label(card,s,13,gray).pack(anchor='w',padx=12,pady=(5,0))
            l=label(card,'—',23,ink,True);l.pack(anchor='w',padx=12,pady=(2,12));self.nums.append(l)
        label(self.body,'私有内存趋势     /     最近 60 次采样',15,ink,True).pack(anchor='w')
        self.graph=tk.Canvas(self.body,bg=white,highlightthickness=0,height=180)
        self.graph.pack(fill='both',expand=True,pady=10)
        self.graph.bind('<Configure>',lambda _:self.draw())
        label(self.body,'约每 5 秒采样，自动保存为 CSV。内存上涨本身不能证明存在泄漏。',13,gray).pack(anchor='w')
        self.draw()
    def toggle(self):
        if self.busy and not self.mon:return
        self.mon=not self.mon;self.session+=1
        if self.mon:
            self.points=[];self.csv=OUT/time.strftime('monitor_%Y%m%d_%H%M%S.csv')
            self.poll(self.session)
        self.show(2)
    def poll(self,k):
        if k!=self.session or not self.mon:return
        target=self.r/'gbr.exe'
        def worker():
            try:self.q.put((k,plus.sample(target),None))
            except Exception as ex:self.q.put((k,None,str(ex)))
        threading.Thread(target=worker,daemon=True).start()
    def update_sample(self,rows,err):
        if err:self.mon=False;self.say(err)
        elif rows:
            try:
                OUT.mkdir(parents=True,exist_ok=True)
                if not self.points:
                    self.csv.write_text('Time,PID,PrivateBytes,WorkingSetBytes,VirtualBytes,Handles\n','utf-8-sig')
                now=time.strftime('%H:%M:%S')
                pid,pr,ws,vm,h=map(int,rows[0].split(','))
                with self.csv.open('a',encoding='utf8') as out:print(time.strftime('%Y-%m-%dT')+now+','+rows[0],file=out)
                self.points.append((now,pr/1048576,ws/1048576,vm/1048576,h))
                self.points=self.points[-60:]
            except Exception as ex:self.mon=False;self.say(str(ex))
        elif self.points:self.mon=False;self.say('游戏已退出，监测记录已保存。')
        if self.mon:
            k=self.session;self.after(5000,lambda:self.poll(k))
        if self.page==2:self.show(2) if not self.mon else self.draw()
    def draw(self):
        cv=self.graph;cv.delete('all');w=cv.winfo_width();h=cv.winfo_height()
        self.ms.config(text=('监测中' if self.points else '等待游戏启动') if self.mon else '监测已停止')
        if not self.points:
            cv.create_text(w/2,h/2,text='开始监测后，在 Steam 中启动游戏',fill=gray,font=font(15));return
        for j,num in enumerate(self.nums):num.config(text=f'{self.points[-1][j+1]:,.0f}')
        peak=max(1,max(p[1] for p in self.points)*1.1)
        for i in range(5):
            y=20+(h-56)*i/4;cv.create_line(65,y,w-24,y,fill='#e5edf0')
            cv.create_text(53,y,text=f'{peak*(1-i/4):.0f}',anchor='e',fill=gray,font=font(12))
        pts=[(65+(w-89)*i/max(1,len(self.points)-1),h-36-(h-56)*p[1]/peak) for i,p in enumerate(self.points)]
        if len(pts)>1:cv.create_line(*pts,fill=teal,width=3)
        x,y=pts[-1];cv.create_oval(x-4,y-4,x+4,y+4,fill=teal,outline='')
        for x,i,an in [(65,0,'w'),(w-24,-1,'e')]:cv.create_text(x,h-16,text=self.points[i][0],fill=gray,font=font(12),anchor=an)
    def open(self,path,create=False):
        if create:path.mkdir(parents=True,exist_ok=True)
        if path.is_dir():os.startfile(path)
        else:self.say('目录不存在，请先执行相应操作。')
    def pick(self,title,values):
        label(self.body,title,15,ink,True).pack(anchor='w',pady=8)
        box=ttk.Combobox(self.body,values=values,state='readonly',font=font(15))
        box.pack(fill='x',ipady=5)
        if values:box.current(0)
        row=frame(self.body,bg);row.pack(fill='x',pady=14)
        return box,row
    def paks(self):
        box,row=self.pick('选择游戏资源包',self.data['paks'])
        def work():
            if box.get():self.open(Path(e.work_dir_for(str(self.r),str(self.r/box.get())))/'files')
        btn(row,'解包',lambda:box.get() and self.action('extract',box.get()),True).pack(side='left')
        btn(row,'打开编辑目录',work).pack(side='left',padx=10)
        btn(row,'写回资源包',lambda:box.get() and self.action('pack',box.get(),'将备份并写回 '+box.get()+'，包括编辑目录中的新增文件。')).pack(side='left')
        btn(row,'检查全部资源包',lambda:self.action('verify')).pack(side='right')
        textview(self.body,'编辑步骤\n\n1    选择资源包，点击“解包”。已有工作目录会保留。\n\n2    打开编辑目录，用文本编辑器修改 XML 或 VS 文件。\n\n3    退出游戏，点击“写回资源包”。写入前会备份游戏中的原文件。\n\n若 Steam 更新了原文件，请先保留并移走旧工作目录，再重新解包。\n\n工作目录位于游戏目录下的 ImperivmPlus\\_work。')
    def restore(self):
        ds=self.data['backups'];box,row=self.pick('修复备份    /    按时间从新到旧',[d.name for d in ds])
        info=textview(self.body,'暂无修复备份。4GB 补丁请到“修复与增强”中还原。')
        def update(*args):
            try:s='\n'.join('  •   '+f['path'] for f in entries(self.r,ds[box.current()]))
            except Exception as ex:s=str(ex)
            info.config(state='normal');info.delete('1.0','end');info.insert('end','备份包含以下文件\n\n'+s+'\n\n恢复前会自动备份当前文件。恢复整个资源包也会覆盖该包的后续改动。\n4GB 补丁请在“修复与增强”页单独还原。');info.config(state='disabled')
        if ds:
            box.bind('<<ComboboxSelected>>',update);update()
            btn(row,'恢复所选备份',lambda:self.action('restore',ds[box.current()],'即将用 '+box.get()+' 中的文件覆盖当前版本。'),True).pack(side='left')
            btn(row,'查看备份目录',lambda:self.open(ds[box.current()])).pack(side='left',padx=10)

if __name__=='__main__':
    import ctypes
    mutex=ctypes.windll.kernel32.CreateMutexW
    mutex.restype=ctypes.c_void_p
    handle=mutex(None,0,'Local\\ImperivmPlus2Desktop')
    if ctypes.windll.kernel32.GetLastError()==183:
        messagebox.showinfo('Imperivm Plus','工具已在运行，请切换到已有窗口。')
    elif len(sys.argv)==3 and sys.argv[1]=='--test-copy':
        from test_clean import exercise
        exercise(Path(sys.argv[2]).resolve())
    elif '--self-test' in sys.argv:
        a=App(Path(sys.argv[2]).resolve() if len(sys.argv)==3 else plus.DEFAULT)
        a.withdraw()
        a.report_callback_exception=lambda *e:sys.exit(3)
        def test():
            if not a.data:
                a.after(100,test);return
            if any(status not in ("ok","todo") for status,_ in a.data["rows"]):sys.exit(4)
            for i in range(5):
                a.show(i);a.update_idletasks()
                def links(w):
                    if isinstance(w,tk.Button) and w['text']=='>详细':yield w
                    for child in w.winfo_children():yield from links(child)
                buttons=list(links(a))
                if len(buttons)!=(1 if i else 7):sys.exit(5)
                for button in buttons:
                    button.invoke()
                    a.update_idletasks()
                    windows=[t for t in a.winfo_children() if isinstance(t,tk.Toplevel)]
                    if len(windows)!=1:sys.exit(6)
                    windows[0].destroy()
            a.destroy()
        a.after(100,test)
        a.after(12000,lambda:sys.exit(2))
        a.mainloop()
    else:
        App().mainloop()



