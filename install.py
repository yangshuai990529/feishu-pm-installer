"""Install/update the published stable branch. Requires Git and OpenSSH."""
import os,sys,shutil,subprocess,shlex,tempfile,contextlib,plistlib,datetime,re
from pathlib import Path
WIN=os.name=='nt'
BASE=Path.home()/'.feishu-pm'
DIR=BASE/'distribution'
KEY=DIR/'deploy'
DEST=Path.home()/'.agents/skills/feishu-project-manager'
URL='ssh://git@ssh.github.com:443/yangshuai990529/feishu-project-manager.git'
HOST='[ssh.github.com]:443 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl'
ME=Path(__file__).resolve()
LABEL='local.feishupm.autoupdate'
GIT=shutil.which('git')
def tool(name):
    exe=shutil.which(name)
    if not exe and WIN and GIT:
        p=Path(GIT).parent.parent/'usr/bin'/(name+'.exe')
        if p.exists():exe=str(p)
    if not exe:raise RuntimeError('请先安装 '+name)
    return exe
def secure(path):
    if WIN:
        sid=re.search(r'S-1-\d+(?:-\d+)+',subprocess.check_output(['whoami','/user','/fo','csv','/nh']).decode('ascii','ignore')).group()
        subprocess.run(['icacls',str(path),'/inheritance:r','/grant:r','*'+sid+':F'],check=True,stdout=subprocess.DEVNULL)
    else:path.chmod(0o600)
def git(*args,cwd=None,key=KEY):
    cmd=[Path(tool('ssh')).as_posix(),'-F','none','-p','443','-o','IdentitiesOnly=yes','-o','IdentityAgent=none','-o','BatchMode=yes','-o','ConnectTimeout=15','-o','StrictHostKeyChecking=yes','-o','GlobalKnownHostsFile=none','-o','UserKnownHostsFile="'+(DIR/'known_hosts').as_posix()+'"','-i',key.as_posix()]
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_SSH_COMMAND=shlex.join(cmd),GIT_SSH_VARIANT='ssh',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.check_output([tool('git'),'-c','core.hooksPath='+str(DIR/'empty-hooks'),*args],env=env,cwd=cwd,timeout=120,encoding='utf8').rstrip()
def provision():
    if not sys.stdin.isatty():raise RuntimeError('请在本机交互终端执行安装')
    with tempfile.TemporaryDirectory(dir=DIR) as work:
        temp=Path(work)/'new'
        shutil.copyfile(ME.with_name('access.enc'),temp)
        secure(temp)
        print('请输入分发人单独提供的安装口令，输入时不显示。',flush=True)
        subprocess.run([tool('ssh-keygen'),'-p','-N','','-f',str(temp)],check=True)
        secure(temp)
        git('ls-remote','--exit-code',URL,'refs/heads/stable',key=temp)
        temp.replace(KEY)
        secure(KEY)
def dirty():
    return any(not (x.startswith('!! ') and (x.endswith('.pyc') or x.endswith('.DS_Store'))) for x in git('status','--porcelain','--ignored','--untracked-files=all',cwd=DEST).splitlines())
def update():
    DEST.parent.mkdir(parents=True,exist_ok=True)
    prev=None
    if DEST.exists():
        if DEST.is_symlink() or not (DEST/'.git').is_dir() or git('remote','get-url','origin',cwd=DEST)!=URL:
            raise RuntimeError('已有其他安装，请先将原 Skill 移到 skills 目录外备份，保留 .feishu-pm')
        if dirty():
            raise RuntimeError('本地存在修改或额外文件，已停止自动更新，请备份后处理')
        prev=git('rev-parse','HEAD',cwd=DEST)
        latest=git('ls-remote','--exit-code',URL,'refs/heads/stable').split()[0]
        if prev==latest:return '已是最新版本 '+prev[:10]
    with tempfile.TemporaryDirectory(dir=DEST.parent) as temp:
        candidate=Path(temp)/'new'
        git('clone','--single-branch','--branch','stable',URL,str(candidate))
        if prev:git('merge-base','--is-ancestor',prev,'HEAD',cwd=candidate)
        commit=git('rev-parse','HEAD',cwd=candidate)
        for f in ('SKILL.md','assets/blueprint.json','scripts/pm.py','scripts/distribute.py'):
            if not (candidate/f).is_file():raise RuntimeError('下载不完整')
        subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','scripts','-p','test_*.py'],cwd=candidate,check=True,timeout=90,stdout=subprocess.DEVNULL)
        if prev:
            if dirty() or git('rev-parse','HEAD',cwd=DEST)!=prev:raise RuntimeError('更新期间本地发生变化')
            old=DEST.parent.parent/('feishu-pm-backup-'+prev[:10])
            if old.exists():raise RuntimeError('同版本备份已存在，请先核对')
            DEST.rename(old)
        try:candidate.rename(DEST)
        except BaseException:
            if prev:old.rename(DEST)
            raise
        return '安装完成 '+commit[:10]+' '+str(DEST)
def schedule(enable):
    job=DIR/'updater.py'
    if enable and ME!=job:
        shutil.copyfile(ME,job)
    if WIN:
        code=r"""
$ErrorActionPreference='Stop'
$n='FeishuPMUpdate-'+[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
if($env:FPM_ON -eq '1'){
 $a=New-ScheduledTaskAction -Execute $env:FPM_PY -Argument ('-B "'+$env:FPM_JOB+'" daily')
 $t=New-ScheduledTaskTrigger -Daily -At ([datetime]::Today.AddHours(12).AddMinutes(30))
 $s=New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
 $p=New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
 Register-ScheduledTask -TaskName $n -Action $a -Trigger $t -Settings $s -Principal $p -Force | Out-Null
} elseif(Get-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue){Unregister-ScheduledTask -TaskName $n -Confirm:$false}
"""
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],env=dict(os.environ,FPM_ON=str(int(enable)),FPM_JOB=str(job),FPM_PY=str(Path(sys.executable).with_name('pythonw.exe'))),check=True)
    elif sys.platform=='darwin':
        plist=Path.home()/'Library/LaunchAgents'/(LABEL+'.plist')
        domain='gui/'+str(os.getuid())
        if plist.exists():
            subprocess.run(['launchctl','bootout',domain+'/'+LABEL],capture_output=True)
            plist.unlink()
        if enable:
            plist.parent.mkdir(exist_ok=True,parents=True)
            plist.write_bytes(plistlib.dumps(dict(Label=LABEL,ProgramArguments=[sys.executable,'-B',str(job),'daily'],StartCalendarInterval=dict(Hour=12,Minute=30),EnvironmentVariables={'PATH':os.environ['PATH']})))
            subprocess.run(['launchctl','bootstrap',domain,str(plist)],check=True)
    else:raise RuntimeError('自动更新仅支持 macOS 和 Windows')
def run(action):
    DIR.mkdir(mode=0o700,parents=True,exist_ok=True)
    if action=='off':
        schedule(False)
        return '已关闭自动更新'
    if action not in ['install','update','daily','download']:raise RuntimeError('使用 install / update / off / download')
    (DIR/'known_hosts').write_text(HOST+'\n',encoding='ascii')
    if action in ('install','download'):provision()
    if not KEY.exists():raise RuntimeError('请先执行 install 安装')
    result=update()
    if action=='install':schedule(True)
    return result
if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'install'
    try:
        result=run(action)
        print(result)
        if action in ('install','download','update'):
            print('如需继续配置，请让当前 AI 读取',DEST/'SKILL.md','并按“从安装链接继续配置”执行。')
    except Exception as e:
        result='失败 '+type(e).__name__+' '+str(e)[:240]
        raise
    finally:
        if DIR.exists() and 'result' in globals():(DIR/'last-update.txt').write_text(str(datetime.datetime.now())+' '+result,encoding='utf-8')
