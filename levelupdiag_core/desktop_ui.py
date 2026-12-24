"""Simple Tk desktop console for Daat_Diag; no Orgo, databases or public listeners."""
from __future__ import annotations
import json
import os
import queue
import subprocess
import sys
import time
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from .progress import decode_event

COLOR={'PASS':'#107c52','WARN':'#946700','BLOCKED':'#a56600','FAIL':'#b42335','ERROR':'#b42335','INFRA_ERROR':'#b42335','CONFIG_ERROR':'#b42335'}


def _wormhole_button(parent):
    """Open the ecosystem navigator without sending diagnostic data."""
    import webbrowser
    from tkinter import PhotoImage, TclError

    def open_wormhole():
        url = "http://127.0.0.1:47653/"
        try:
            if webbrowser.open_new_tab(url):
                return
        except (OSError, webbrowser.Error):
            pass
        messagebox.showerror("Wormhole", f"Aucun navigateur ne s’est ouvert. Ouvrez cette adresse manuellement.\n{url}", parent=parent)

    button = ttk.Button(
        parent, text="Ouvrir Wormhole", command=open_wormhole,
        takefocus=True, cursor="hand2", padding=(6, 3),
    )
    # Embedded UCKK symbol keeps the launcher independent of the working directory.
    symbol = (
        "iVBORw0KGgoAAAANSUhEUgAAAC4AAAAUCAYAAADyWA/8AAACzElEQVR42s2Vz29UVRTHP+f2DVjeKB"
        "0C2GjKtKhhgfwHEDYQ48YFhEQ3NISZYdoGEkBDAsGEGNKFhQKhM51OgSUrt7pz2YVxJRsSjSLFVI2G"
        "TtB5tDPvfllMUeOP0Jl5JZ7kJu/lvu/7fu55552DJFa7Bo7li9li/mA7mmetVwqFzdli7mK7OkcbIa"
        "c5UHl7Pv8yCUXQ4y9JpNrVtQU+X6p+Jfg0DjSTBPTAaGEvcDBlwcSaggN4gnNg+7KjuUPdQL9x4sR6"
        "J00LK39TLv+85uDz5fIPmF1FVnp9ZGRrp+CNRnQe2BY0NNGJ3nUi6l2Kx4G4SfNKJ/rto0d3CN6XWe"
        "nbavWn5wZ+98aNR8guCt4bLOYPtKO1CxdcjM0C3sV2udMv5joVbpFNg76WMTWQy21arW7bj/N5ZLsF"
        "pXuVysJzB/+yUmkgOwv0u9TqMjc0dqQfbByoB00+7ubndt2I71dmPwHmgOHB0cLbz5wDvmcSyHRT24"
        "mAS5JHJ1cuq0Mnj/T9Z4mMFN4S9i7w2zr1dJXtrsFb7XH2C8Ft4FW/FIz/66A5darX0BSAYLKTvp04"
        "OIBvcgaoI45li/n9/zCJHn0IvIZYNEtNJuGZCPiDavWBwRXAMM1sHRtL/1kiuTeB0wAyJr4vlR7+b8"
        "AB6m7dOLAANtgbL3/0tGcbNg2kgF82LPtrSfmZpKTeRXakkAfNAN6c7ZH3u2iBY9IH96ZnJ5LySizj"
        "APd/XbwJ3AGcPJ+BXV/ZWog3vDSVpFfXGe8/fDhMh2HYsOU0uAziODD8t8c+l/wZC3oifBzB+ocuiq"
        "Lvbt163DH40NjRrG/aTjmFYBlJoTMXyvs05vqQQhmhwYvARiAt/rjvA6ybUQAsAnUgAmqt7mQRRg1U"
        "x4jwqpnZ7xiPBTVJc0HcZBjjHdTyNwxJYLa0IvwrWQ2oGWscJgdkgAwCzNDTY7YYX3gCgF2RFDNsRC"
        "4AAAAASUVORK5CYII="
    )
    try:
        button.wormhole_logo = PhotoImage(master=button, data=symbol)
    except TclError:
        button.configure(text="kOA · Ouvrir Wormhole")
    else:
        button.configure(image=button.wormhole_logo, compound="left")

    def on_return(_event):
        button.invoke()
        return "break"

    button.bind("<Return>", on_return)
    return button


class Desktop(tk.Tk):
    def __init__(self,tool:Path):
        super().__init__(); self.tool=Path(tool); self.q=queue.Queue();self.busy=False;self.last=None
        self.title('Daat_Diag 1.4.2 — pont informationnel et feedback');self.geometry('1250x920');self.minsize(900,680)
        self.workspace=tk.StringVar(value=r'C:\mycode')
        self.target=tk.StringVar(value=r'C:\mycode\Interaction-Kernel\Daat')
        self.state=tk.StringVar(value='Prêt — aucune validation exécutée')
        self.message=tk.StringVar(value='Diagnostic non destructif. Aucun Kristal produit; droits et intégrations externes distincts.')
        self.summary=None
        self.done_levels=set();self.progress_total=0;self.progress_count=0;self.current_run_id=None
        self.start_time=None
        self.progress_text=tk.StringVar(value='0/0 niveaux — aucun diagnostic en cours')
        self.counts_text=tk.StringVar(value='')
        self.elapsed_text=tk.StringVar(value='')
        self._make();self.after(150,self._poll)

    def _make(self):
        wrap=ttk.Frame(self,padding=16);wrap.pack(fill='both',expand=True)
        wormhole_bar = ttk.Frame(wrap)
        wormhole_bar.pack(fill="x")
        _wormhole_button(wormhole_bar).pack(side="left", padx=(0, 10))
        title=ttk.Label(wormhole_bar,text='Daat_Diag',font=('Segoe UI',24,'bold'));title.pack(side="left")
        ttk.Label(wrap,text='Validation du pont Daat 0.5 : registres, droits, imports, contexte ChatGPT, lots, refus et feedback').pack(anchor='w',pady=(0,12))
        locations=ttk.LabelFrame(wrap,text='Chemins locaux kOA',padding=10);locations.pack(fill='x')
        ttk.Label(locations,text='Racine kOA').grid(row=0,column=0,sticky='w')
        ttk.Entry(locations,textvariable=self.workspace).grid(row=0,column=1,sticky='ew',padx=10,pady=3)
        ttk.Label(locations,text='Dépôt Daat').grid(row=1,column=0,sticky='w')
        ttk.Entry(locations,textvariable=self.target).grid(row=1,column=1,sticky='ew',padx=10,pady=3)
        ttk.Button(locations,text='Choisir…',command=self._browse).grid(row=1,column=2)
        locations.grid_columnconfigure(1,weight=1)
        actions=ttk.Frame(wrap);actions.pack(fill='x',pady=(14,8))
        for name,label in [('baseline','1. Dépôt'),('pont-local','2. Pont local'),('local','3. Tests locaux'),('complet-local','Tout diagnostiquer (local)')]:
            b=ttk.Button(actions,text=label,command=lambda key=name:self._start(key));b.pack(side='left',padx=(0,9));setattr(self,'button_'+name,b)
        ttk.Label(wrap,textvariable=self.state,font=('Segoe UI',11,'bold')).pack(anchor='w',pady=(2,5))
        progress_frame=ttk.Frame(wrap);progress_frame.pack(fill='x',pady=(4,8))
        self.progress=ttk.Progressbar(progress_frame,orient='horizontal',mode='determinate',maximum=1,value=0)
        self.progress.pack(side='left',fill='x',expand=True,padx=(0,10))
        ttk.Label(progress_frame,textvariable=self.elapsed_text,width=11,anchor='e').pack(side='right',padx=(5,0))
        ttk.Label(progress_frame,textvariable=self.progress_text,width=29,anchor='e').pack(side='right')
        ttk.Label(wrap,textvariable=self.message,wraplength=900).pack(anchor='w',pady=(0,3))
        ttk.Label(wrap,textvariable=self.counts_text,foreground='#444444').pack(anchor='w',pady=(0,8))
        stages_box=ttk.LabelFrame(wrap,text='Pont fonctionnel — preuves locales et limites externes',padding=7)
        stages_box.pack(fill='x',pady=(2,10))
        self.stage_tree=ttk.Treeview(stages_box,columns=('state','name'),show='headings',height=6,selectmode='browse')
        self.stage_tree.heading('state',text='Qualification');self.stage_tree.heading('name',text='Étape')
        self.stage_tree.column('state',width=220,stretch=False);self.stage_tree.column('name',width=750)
        self.stage_tree.pack(fill='x');self.stage_tree.bind('<<TreeviewSelect>>',self._stage_selected)
        paned=ttk.Panedwindow(wrap,orient='vertical');paned.pack(fill='both',expand=True)
        top=ttk.Frame(paned);paned.add(top,weight=3)
        self.tree=ttk.Treeview(top,columns=('verdict','title'),show='headings',selectmode='browse')
        self.tree.heading('verdict',text='Verdict');self.tree.heading('title',text='Niveau')
        self.tree.column('verdict',width=110,stretch=False);self.tree.column('title',width=650)
        scroll=ttk.Scrollbar(top,orient='vertical',command=self.tree.yview);self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side='left',fill='both',expand=True);scroll.pack(side='right',fill='y');self.tree.bind('<<TreeviewSelect>>',self._selected)
        bottom=ttk.Frame(paned);paned.add(bottom,weight=4)
        ttk.Label(bottom,text='Détails complets (preuves, chemins, empreintes et corrections)').pack(anchor='w')
        logframe=ttk.Frame(bottom);logframe.pack(fill='both',expand=True)
        self.log=tk.Text(logframe,height=16,wrap='word',font=('Consolas',10),state='disabled')
        logscr=ttk.Scrollbar(logframe,orient='vertical',command=self.log.yview)
        self.log.configure(yscrollcommand=logscr.set)
        self.log.pack(side='left',fill='both',expand=True)
        logscr.pack(side='right',fill='y')
        bar=ttk.Frame(wrap);bar.pack(fill='x',pady=(10,0))
        ttk.Button(bar,text='Ouvrir le rapport local',command=self._open_latest).pack(side='left')
        ttk.Button(bar,text='Copier le résumé',command=self._copy).pack(side='left',padx=8)
        ttk.Button(bar,text='Ouvrir feedback complet',command=self._open_feedback).pack(side='left',padx=4)
        ttk.Button(bar,text='Copier feedback complet',command=self._copy_feedback).pack(side='left',padx=4)
        ttk.Button(bar,text='Ouvrir ZIP feedback',command=self._open_feedback_zip).pack(side='left',padx=4)
        ttk.Label(bar,text='Aucune écriture dans les autres dépôts.').pack(side='right')

    def _append(self,line):
        self.log.configure(state='normal');self.log.insert('end',line+'\n');self.log.see('end');self.log.configure(state='disabled')

    def _browse(self):
        path=filedialog.askdirectory(initialdir=self.target.get() or self.workspace.get())
        if path:self.target.set(path)

    def _start(self,selection):
        if self.busy:return
        work=Path(self.workspace.get()).expanduser();target=Path(self.target.get()).expanduser()
        if not work.is_dir() or not target.is_dir():
            messagebox.showerror('Chemins incorrects','Sélectionne les dossiers kOA et Daat existants.');return
        self.busy=True;self.start_time=time.monotonic();self.elapsed_text.set('0 s');self.state.set('Validation '+selection+' en cours…')
        self.done_levels=set();self.progress_total=0;self.progress_count=0;self.current_run_id=None
        self.progress.configure(maximum=1,value=0);self.progress_text.set('Préparation…')
        self.counts_text.set('');self.summary=None
        for key in ('baseline','pont-local','local','complet-local'):getattr(self,'button_'+key).configure(state='disabled')
        self.tree.delete(*self.tree.get_children());self.stage_tree.delete(*self.stage_tree.get_children());self._append('▶ '+selection)
        env=os.environ.copy();env['DAAT_DIAG_WORKSPACE']=str(work.resolve())
        env['PYTHONDONTWRITEBYTECODE']='1'
        # GUI may run under pythonw.exe. CLI requires python.exe for a piped stdout.
        interpreter=Path(sys.executable)
        if os.name=='nt' and interpreter.name.lower()=='pythonw.exe':
            interpreter=interpreter.with_name('python.exe')
        argv=[str(interpreter),'-u',str(self.tool/'daat_diag.py'),'--target',str(target.resolve()),
              'run',selection,'--progress-json']
        def worker():
            try:
                kw={'cwd':str(self.tool),'env':env,'stdin':subprocess.DEVNULL,'stdout':subprocess.PIPE,
                    'stderr':subprocess.STDOUT,'encoding':'utf-8','errors':'replace','text':True,'shell':False}
                if os.name=='nt':kw['creationflags']=getattr(subprocess,'CREATE_NO_WINDOW',0)
                process=subprocess.Popen(argv,**kw)
                with process.stdout:
                    for line in process.stdout:
                        raw=line.rstrip()
                        try: progress=decode_event(raw)
                        except (ValueError,TypeError) as exc:
                            self.q.put(('log','Événement de progression ignoré : '+str(exc)))
                            continue
                        if progress is not None:self.q.put(('progress',progress))
                        else:self.q.put(('log',raw))
                self.q.put(('done',process.wait()))
            except Exception as exc:self.q.put(('error',type(exc).__name__+': '+str(exc)))
        threading.Thread(target=worker,name='daat-diag-worker',daemon=True).start()

    def _poll(self):
        try:
            while True:
                kind,val=self.q.get_nowait()
                if kind=='log':self._append(val)
                elif kind=='progress':self._handle_progress(val)
                elif kind in ('done','error'):
                    if kind=='error':self._append('ERREUR: '+str(val))
                    else:self._append('Code de sortie: '+str(val))
                    self.busy=False
                    if self.start_time is not None:self.elapsed_text.set(f'{int(time.monotonic()-self.start_time)} s')
                    for name in ('baseline','pont-local','local','complet-local'):getattr(self,'button_'+name).configure(state='normal')
                    self._reload_summary()
                    if kind=='error':
                        self.state.set('Erreur de lancement — consulter les détails')
                        self.progress_text.set('Interrompu')
        except queue.Empty:pass
        if self.busy and self.start_time is not None:
            self.elapsed_text.set(f'{int(time.monotonic()-self.start_time)} s')
        self.after(150,self._poll)

    def _handle_progress(self, event):
        kind=event['event']
        if kind=='start':
            self.current_run_id=event.get('run_id')
            self.progress_total=event['total'];self.progress_count=0
            self.progress.configure(maximum=max(1,self.progress_total+1),value=0)
            self.progress_text.set(f'0/{self.progress_total} niveaux (0 %)')
            for row in event.get('levels',[]):
                if isinstance(row,dict) and row.get('id'):
                    self.tree.insert('', 'end', iid=row['id'], values=('EN ATTENTE',row.get('name','')))
        elif kind=='phase':
            self.message.set(str(event.get('title','Traitement en cours')))
        elif kind=='begin':
            lid=event['id']
            if self.tree.exists(lid):self.tree.set(lid,'verdict','EN COURS')
            self.state.set('Exécution : '+str(event.get('name',lid)))
        elif kind=='level':
            lid=event['id'];self.done_levels.add(lid)
            self.progress_count=len(self.done_levels)
            self.progress.configure(value=self.progress_count)
            percent=round(100*self.progress_count/max(1,self.progress_total+1))
            self.progress_text.set(f'{self.progress_count}/{self.progress_total} niveaux ({percent} %)')
            if self.tree.exists(lid):self.tree.item(lid,values=(event.get('verdict','?'),event.get('name',lid)))
            self.counts_text.set('Terminé : '+str(self.progress_count)+' niveau(x); rapport en préparation…')
        elif kind=='finish':
            self.progress.configure(value=max(1,self.progress_total+1))
            self.progress_text.set(f'{self.progress_total}/{self.progress_total} niveaux (100 %)')
            counts=event.get('counts',{})
            self.counts_text.set('  ·  '.join(f'{key}: {counts[key]}' for key in ('PASS','WARN','BLOCKED','FAIL','ERROR') if counts.get(key,0)))

    def _reload_summary(self):
        path=self.tool/'.daat_diag'/'latest'/'summary.json'
        try:
            if self.current_run_id is None:
                self.state.set('Aucun nouveau rapport : la campagne ne s’est pas lancée')
                self.message.set('Vérifier le journal ci-dessous. Les anciens résultats ne sont pas réutilisés.')
                return
            data=json.loads(path.read_text(encoding='utf-8'))
            if self.current_run_id is not None and data.get('run_id')!=self.current_run_id:
                self.state.set('Campagne interrompue avant production du rapport')
                self.message.set('Aucun nouveau rapport disponible; les anciens résultats ne sont pas affichés.')
                self.counts_text.set('');return
            self.summary=data
            verdict=self.summary.get('verdict','INCONNU');self.state.set('Dernier verdict : '+verdict)
            levels=self.summary.get('levels',[])
            self.progress_total=len(levels);self.progress_count=len(levels)
            self.progress.configure(maximum=max(1,len(levels)+1),value=len(levels)+1)
            self.progress_text.set(f'{len(levels)}/{len(levels)} niveaux (100 %)')
            counts=self.summary.get('counts',{})
            self.counts_text.set('  ·  '.join(f'{key}: {counts[key]}' for key in ('PASS','WARN','BLOCKED','FAIL','ERROR') if counts.get(key,0)))
            self.message.set('BLOCKED : qualification propriétaire manquante, pas une erreur du programme. Aucune publication effectuée.')
            self.tree.delete(*self.tree.get_children())
            self.stage_tree.delete(*self.stage_tree.get_children())
            for stage in self.summary.get('chain_stages',[]):
                self.stage_tree.insert('', 'end',iid=stage['id'],values=(stage['status'],stage['name']))
            for level in self.summary.get('levels',[]):
                self.tree.insert('', 'end', iid=level['id'],values=(level['verdict'],level['name']))
        except (OSError,ValueError):self.state.set('Diagnostic interrompu : aucun nouveau rapport valide disponible.')

    def _stage_selected(self,_):
        if not self.summary:return
        chosen=self.stage_tree.selection()
        if not chosen:return
        stage=next((x for x in self.summary.get('chain_stages',[]) if x['id']==chosen[0]),None)
        if not stage:return
        self.log.configure(state='normal');self.log.delete('1.0','end')
        self.log.insert('end',stage['name']+' — '+stage['status']+'\n\n')
        for item,value in stage['local_checks'].items():
            self.log.insert('end',value+'  '+item+'\n')
        self.log.insert('end','\nAutorisations / qualifications propriétaires :\n')
        for item,value in stage['owner_gates'].items():
            self.log.insert('end',value+'  '+item+'\n')
        self.log.insert('end','\nAucune publication ni activation effectuée.\n')
        self.log.configure(state='disabled')

    def _selected(self,_):
        chosen=self.tree.selection()
        if not chosen:return
        lid=chosen[0];path=self.tool/'.daat_diag'/'latest'/lid/'result.json'
        if self.busy:
            self._append('Détails disponibles une fois le niveau terminé et le rapport finalisé.')
            return
        try:
            data=json.loads(path.read_text(encoding='utf-8'))
            self.log.configure(state='normal');self.log.delete('1.0','end')
            self.log.insert('end',f'{lid} — {data.get("level_name")} — {data.get("verdict")}\n')
            self.log.insert('end','Niveau vérifié : '+str(data.get('ended_at'))+'\n')
            if data.get('metrics'):
                self.log.insert('end','\nMÉTRIQUES\n'+json.dumps(data['metrics'],indent=2,ensure_ascii=False)+'\n')
            for idx,finding in enumerate(data.get('findings',[]),1):
                self.log.insert('end',f'\n── Constat {idx} : [{finding.get("verdict")}] {finding.get("id")} ──\n')
                self.log.insert('end',str(finding.get('message',''))+'\n')
                if finding.get('recommendation'):self.log.insert('end','ACTION : '+str(finding['recommendation'])+'\n')
                if finding.get('path'):self.log.insert('end','CHEMIN : '+str(finding['path'])+'\n')
                if finding.get('evidence') is not None:
                    self.log.insert('end','PREUVES :\n'+json.dumps(finding['evidence'],indent=2,ensure_ascii=False)+'\n')
                if finding.get('data') is not None:
                    self.log.insert('end','DONNÉES :\n'+json.dumps(finding['data'],indent=2,ensure_ascii=False)+'\n')
            self.log.insert('end','\nRapport partageable : .daat_diag/latest/FEEDBACK-DAAT.md\n')
            self.log.configure(state='disabled');self.log.see('1.0')
        except (OSError,ValueError) as exc:self._append('Rapport non disponible: '+str(exc))

    def _open_latest(self):
        path=self.tool/'.daat_diag'/'latest'/'summary.json'
        if not path.exists():messagebox.showinfo('Rapport','Aucun rapport encore produit.');return
        try:
            if os.name=='nt':os.startfile(str(path))
            else:messagebox.showinfo('Rapport',str(path))
        except OSError as exc:messagebox.showerror('Rapport',str(exc))

    def _current_feedback_path(self, name):
        if not self.summary or self.summary.get('run_id')!=self.current_run_id:return None
        p=self.tool/'.daat_diag'/'latest'/name
        return p if p.is_file() else None

    def _open_feedback(self):
        p=self._current_feedback_path('FEEDBACK-DAAT.md')
        if not p:
            messagebox.showinfo('Feedback','Aucun feedback de la campagne actuelle.');return
        try:
            if os.name=='nt':os.startfile(str(p))
            else:messagebox.showinfo('Feedback',str(p))
        except OSError as exc:messagebox.showerror('Feedback',str(exc))

    def _open_feedback_zip(self):
        p=self._current_feedback_path('Daat_Diag_FEEDBACK.zip') or self._current_feedback_path('DaAT_Diag_FEEDBACK.zip')
        if not p:
            messagebox.showinfo('Feedback','Aucun ZIP de la campagne actuelle.');return
        try:
            if os.name=='nt':os.startfile(str(p))
            else:messagebox.showinfo('Feedback',str(p))
        except OSError as exc:messagebox.showerror('Feedback',str(exc))

    def _copy_feedback(self):
        p=self._current_feedback_path('FEEDBACK-DAAT.md')
        if not p:return
        if p.stat().st_size>2_000_000:
            messagebox.showwarning('Feedback','Rapport trop volumineux pour le presse-papiers; ouvre le fichier.');return
        self.clipboard_clear();self.clipboard_append(p.read_text(encoding='utf-8'))
        self.message.set('Feedback complet copié — examine les données avant de les partager.')

    def _copy(self):
        if not self.summary:return
        text='Daat_Diag '+self.summary.get('selection','')+' : '+self.summary.get('verdict','')+'\n'
        text+='\n'.join(x.get('id','')+' '+x.get('verdict','')+' '+x.get('name','') for x in self.summary.get('levels',[]))
        self.clipboard_clear();self.clipboard_append(text)

def main(tool:Path):
    app=Desktop(tool);app.mainloop()
