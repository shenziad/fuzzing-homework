"""Typeset the archived experiment. Run from the project root with ReportLab."""
from pathlib import Path
import csv, math, re, subprocess
from statistics import mean
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

for alias, path in [('zh','droid/DroidSansFallbackFull'), ('regular','dejavu/DejaVuSans'),
                    ('bold','dejavu/DejaVuSans-Bold'), ('mono','dejavu/DejaVuSansMono')]:
    fm.registerFont(TTFont(alias,'/usr/share/fonts/truetype/'+path+'.ttf'))
root = Path('results/full')
def readfile(name):
    with (root/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))
stats={(r['method'],r['metric']):(float(r['mean']),float(r['sd'])) for r in readfile('summary')}
rates={(r['method'],r['rule']):float(r['mean']) for r in readfile('rule_rates')}
paths=readfile('coverage')
M='ABCD'
navy='#142C43';teal='#00766C';grey='#4D6476';line='#D5E1E5';pale='#EDF5F5';white='#FFFFFF'
colors=['#697D94','#AC5B27','#3965B0',teal]
labels=['A  随机','B  变异','C  语法','D  优化感知']
W,H=595,842
def fill(color): c.setFillColor(HexColor(color))
def rect(x,y,w,h,col):
    fill(col);c.rect(x,H-y-h,w,h,stroke=0,fill=1)
def seg(x,y,u,v,col=line,s=0.65):
    c.setStrokeColor(HexColor(col));c.setLineWidth(s);c.line(x,H-y,u,H-v)
def font(a,f):
    return 'zh' if ord(a)>9000 or a in '，。、（）《》“”【】；：！？' else f
def width(t,z,f='regular'):
    return sum(fm.stringWidth(a,font(a,f),z) for a in t)
def txt(x,y,t,z=10.5,col=navy,f='regular',align='left'):
    w=width(t,z,f)
    if align=='center':x-=w/2
    if align=='right':x-=w
    fill(col)
    if x+w>W-1 or x<0: print('overflow',t)
    for q in re.findall(r'[\u3000-\uffff]+|[^\u3000-\uffff]+',t):
        fn=font(q[0],f)
        c.setFont(fn,z);c.drawString(x,H-y,q);x+=fm.stringWidth(q,fn,z)
def para(y,t,z=11,lead=18,x=42,w=511,col=navy):
    s=''
    for token in re.findall(r'[A-Za-z0-9%_.+-]+|.',t):
        if width(s+token,z)>w and token not in '，。、）”':
            txt(x,y,s,z,col);s='';y+=lead
        s+=token
    if s:txt(x,y,s,z,col)
    return y
def title(i,sec,t):
    c.bookmarkPage(str(i))
    c.addOutlineEntry(t,str(i))
    rect(42,32,18,4,teal)
    txt(69,38,'FUZZING    /    IR LAB',9,teal,'bold')
    txt(553,38,sec,9,grey,'bold','right')
    seg(42,52,553,52)
    txt(42,95,t,23,navy,'bold')
    seg(42,792,553,792)
    txt(42,813,'中间代码优化  /  输入质量与优化行为                                      2026.12.13',8.3,grey)
    txt(553,813,f'{i:02d}    /    16',9,teal,'bold','right')
def sub(y,t):
    rect(42,y-11,3,13,teal);txt(53,y,t,13.5,teal,'bold')
def table(y,rows,cols,h=26,z=10):
    assert sum(cols)==511
    for i,row in enumerate(rows):
        rect(42,y,511,h,navy if not i else ('#F1F6F7' if i%2 else white))
        x=42
        for j,(v,w) in enumerate(zip(row,cols,strict=True)):
            if width(v,z)>w-6:print('tight',v,width(v,z),w)
            txt(x+w/2,y+h/2+z*.35,v,z,white if not i else navy,'regular','center');x+=w
        y+=h
    seg(42,y,553,y)
def cap(y,n,t):
    txt(42,y,f'FIG. {n:02d}',9,teal,'bold');txt(93,y,t,10.5,navy)
def datum(m,k,scale=100,d=1):
    a,b=stats[m,k];return f'{a*scale:.{d}f} ± {b*scale:.{d}f}'
def arrow(x,y,u,v):
    seg(x,y,u,v,grey,1)
    a=math.atan2(v-y,u-x)
    for d in (-.48,.48):seg(u,v,u-5*math.cos(a+d),v-5*math.sin(a+d),grey,1)
def figure(n,y):
    c.saveState();c.translate(42,-y);figs[n]();c.restoreState()
def flow():
    for x,y,w,t,q in [(0,49,105,'候选程序','生成与合法性检查'),(144,8,152,'原始 IR','解释执行  ·  12 组输入'),
                      (144,90,152,'优化后 IR','验证定义并解释执行'),(336,49,94,'一致性判断','结构与返回值'),(455,49,56,'记录','逐例')]:
        rect(x,y,w,50,navy if x==336 else pale)
        txt(x+w/2,y+20,t,11,white if x==336 else navy,'bold','center')
        txt(x+w/2,y+37,q,8.6,white if x==336 else grey,'regular','center')
    seg(105,74,124,74,grey,1);seg(124,33,124,115,grey,1)
    for y in [33,115]:
        arrow(124,y,144,y);seg(296,y,316,y,grey,1)
    seg(316,33,316,115,grey,1);arrow(316,74,336,74);arrow(430,74,455,74)
    txt(220,77,'正常版及 6 个单缺陷版',9,teal,'regular','center')
def valid():
    for i,m in enumerate(M):
        y=10+25*i
        txt(0,y+9,labels[i],10,colors[i])
        a,b=stats[m,'valid_rate']
        rect(75,y,329,11,pale);rect(75,y,329*a,11,colors[i])
        for x in [75+329*(a-b),75+329*(a+b)]:seg(x,y-1,x,y+12,navy,.7)
        seg(75+329*(a-b),y+5.5,75+329*(a+b),y+5.5,navy,.7)
        txt(510,y+9,datum(m,'valid_rate',100,2)+'%',10,navy,'regular','right')
def curve():
    for k in [0,25,50,75,100]:
        y=153-1.16*k;seg(36,y,501,y);txt(29,y+3,str(k)+'%',8.5,grey,'regular','right')
    for t in [0,40,80,120,160,200]:
        txt(36+2.325*t,169,str(t),8.5,grey,'regular','center')
    txt(268,185,'累计墙钟时间（毫秒）',9,grey,'regular','center')
    for i,m in enumerate(M):
        x=52+i*116;seg(x,12,x+17,12,colors[i],2);txt(x+22,15,labels[i],9,colors[i])
        series=[[ (float(r['seconds']),int(r['lines'])/int(r['total_lines'])) for r in paths
                  if r['method']==m and int(r['seed'])==seed] for seed in range(8100,8108)]
        prev=0
        for j in range(1,201):
            val=mean(max([p for t,p in run if t<=j/1000],default=0) for run in series)
            x=36+j*2.325
            seg(x-2.325,153-prev*116,x,153-prev*116,colors[i],1.45)
            seg(x,153-prev*116,x,153-val*116,colors[i],1.45)
            prev=val
def heat():
    for j,t in enumerate(['常量折叠','常量传播','代数化简','公共子式','死代码','复制传播']):
        txt(108+j*73,13,t,9.5,grey,'regular','center')
    for i,m in enumerate(M):
        y=22+29*i;txt(0,y+17,labels[i],10,colors[i])
        for j,k in enumerate(['fold','const','alg','cse','dead','copy']):
            a=rates[m,k]
            col='#'+''.join(f'{round(l+(r-l)*a**.75):02x}' for l,r in zip((237,246,245),(0,93,88)))
            rect(72+j*73,y,71,27,col)
            txt(108+j*73,y+17,f'{a*100:.1f}%',10,white if a>.52 else navy,'regular','center')
def cost():
    for x,t in [(175,'检出率  /  0 至 100%'),(405,'每轮耗时  /  0 至 3 秒')]:
        txt(x,13,t,9.5,grey,'regular','center')
    for i,m in enumerate(M):
        y=26+i*26
        txt(0,y+10,labels[i],10,colors[i])
        for x,k,unit in [(73,'detection',1),(305,'seconds',3)]:
            a,b=stats[m,k];rect(x,y,148,11,pale);rect(x,y,148*a/unit,11,colors[i])
            txt(x+155,y+10,f'{a*100:.1f}%' if unit==1 else f'{a:.2f} s',10,navy)
figs={1:flow,2:valid,3:curve,4:heat,5:cost}
from collections import Counter, defaultdict
from statistics import median
from bisect import bisect_right
import gzip
base=Path('extension/data')
def readrows(path):
    with (gzip.open(path,'rt') if str(path).endswith('.gz') else open(path)) as f:
        return list(csv.DictReader(f))
def get(k):return readrows(base/(k+'.csv'))
quality=get('full/quality')
features=readrows(base/'full/features.csv.gz')
signals=get('full/signals')
overlap=get('overlap')
traces=get('full/trajectories')
combinations=get('full/masks')
metrics={(r['method'],r['budget'],r['metric']):r for r in get('summary')}
contrasts={(r['contrast'],r['metric']):r for r in get('contrasts')}
def avg(m,k,rows=quality,**keys):
    values=[float(r[k]) for r in rows if r['method']==m and r[k] and all(r[key]==v for key,v in keys.items())]
    return mean(values) if values else 0
def val(m,k,b='valid',d=2,s=1,field='mean'):
    return f"{s*float(metrics[m,b,k][field]):,.{d}f}"
def brief(y,t):
    rect(42,y,511,54,pale);rect(42,y,3,54,teal)
    end=para(y+21,t,10.2,16,55,486)
    if end>y+45: print('brief overflow',t)
def ratechart():
    for j,(k,lab,col) in enumerate([('valid_s','合法程序 / 秒',navy),('activated_s','激活程序 / 秒',teal)]):
        x=70+225*j
        txt(x,12,lab,10,col)
        for i,m in enumerate(M):
            y=25+26*i
            if not j:txt(0,y+10,labels[i],10,colors[i])
            v=avg(m,k)
            rect(x,y,153,12,pale);rect(x,y,v/700*153,12,col)
            txt(x+201,y+10,f'{v:.1f}',10,col,'regular','right')
def funnel():
    for j,(k,lab) in enumerate([('attempts','候选'),('syntax','语法通过'),('valid','语义通过'),('activated','发生优化')]):
        x=73+j*110
        txt(x+53,13,lab,10,grey,'regular','center')
        for i,m in enumerate(M):
            y=23+i*31
            if not j:txt(0,y+17,labels[i],10,colors[i])
            v=sum(int(r[k]) for r in quality if r['method']==m)
            rect(x,y,105,25,'#F1F5F8');rect(x,y,105*v/12000,25,'#C6E7E3')
            txt(x+52.5,y+16,f'{v:,}',10,navy,'bold','center')
def hist(key,maxx):
    for j in range(0,101,25):
        y=128-j*.96
        seg(33,y,505,y)
        txt(28,y+3,str(j)+'%',8,grey,'regular','right')
    for i,m in enumerate(M):
        x=42+i*113
        rect(x,4,12,8,colors[i]);txt(x+17,12,labels[i],9,grey)
        values=Counter(int(r[key]) for r in features if r['method']==m)
        n=sum(values.values())
        bins=range(1,13) if key=='length' else range(maxx+1)
        w=472/len(bins)
        for a,k in enumerate(bins):
            left=33+w*a
            v=values[k] if k!=maxx else sum(q for b,q in values.items() if b>=k)
            h=96*v/n
            rect(left+w*(.10+i*.20),128-h,w*.18,h,colors[i])
            if not i:txt(left+w*.5,142,str(k)+('+' if k==maxx and key=='depth' else ''),8.6,grey,'regular','center')
def masks():
    top=[16,19,52,48,23,18,55,0]
    for j,k in enumerate(top):
        x=72+55*j
        txt(x+26,12,str(k),9.5,grey,'bold','center')
        for i,m in enumerate(M):
            y=21+i*30
            if not j:txt(0,y+17,labels[i],10,colors[i])
            rs=[r for r in combinations if r['method']==m]
            v=sum(int(r['n']) for r in rs if int(r['mask'])==k)/sum(int(r['n']) for r in rs)
            t=min(v/.26,1)**.7
            col='#'+''.join(f'{round(l+(r-l)*t):02x}' for l,r in zip((237,246,245),(0,93,88)))
            rect(x,y,53,27,col)
            txt(x+26,y+17,f'{100*v:.1f}',9.5,white if t>.58 else navy,'regular','center')
def saturated():
    for i,m in enumerate(['B','C','D']):
        x=106+i*114;seg(x,9,x+16,9,colors[i+1],2);txt(x+21,12,labels[i+1],9,colors[i+1])
    for col,(metric,lab,high) in enumerate([('branches','累计分支覆盖（%）',1),('masks','累计优化组合（种）',36)]):
        x=26+col*265
        txt(x+105,38,lab,10,grey,'regular','center')
        for j in range(5):
            y=175-30*j
            seg(x,y,x+210,y)
            txt(x-5,y+3,str(int((100 if col==0 else 36)*j/4)),8.5,grey,'regular','right')
        for j in [0,500,1000,1500]:
            txt(x+j*.14,190,str(j),8.3,grey,'regular','center')
        for i,m in enumerate('BCD'):
            series=defaultdict(list)
            for r in traces:
                if r['method']==m: series[r['seed']].append((int(r['index']),float(r[metric])))
            prev=0
            for j in range(5,1501,5):
                v=mean(run[bisect_right(run,(j,1e9))-1][1] for run in series.values())
                seg(x+(j-5)*.14,175-120*prev/high,x+j*.14,175-120*v/high,colors[i+1],1.55)
                prev=v
    txt(252,212,'累计候选程序数',9,grey,'regular','center')
def ablation():
    for j,(key,lab,high) in enumerate([('activation','激活率（%）',1),('depth','返回依赖深度',2.3),('entropy','组合熵（bit）',4.2)]):
        x=40+160*j
        txt(x+67,12,lab,9.5,grey,'regular','center')
        for i,m in enumerate(['C','D1','D2','D3']):
            y=27+i*30
            if not j:txt(0,y+10,m if i else 'D0',10,navy,'bold')
            v=float(metrics[m,'valid',key]['mean'])
            rect(x,y,95,12,pale);rect(x,y,95*v/high,12,[colors[2],colors[1],colors[0],colors[3]][i])
            txt(x+137,y+10,f'{100*v:.1f}' if not j else f'{v:.2f}',9.5,navy,'regular','right')
figs.update({6:ratechart,7:funnel,8:lambda:hist('length',12),9:lambda:hist('depth',6),
             10:masks,11:saturated,12:ablation})
def intervals():
    for j,(k,label,high) in enumerate([('entropy','组合熵（bit）',4.3),('masks','组合种类',32)]):
        x=35+j*263
        txt(x+102,12,label,10,grey,'regular','center')
        for a in range(5):
            v=a*(1 if j==0 else 8)
            px=x+v/high*202
            seg(px,21,px,119)
            txt(px,134,str(v),8.6,grey,'regular','center')
        for i,m in enumerate(M):
            y=34+i*24
            txt(x-14,y+3,m,9,colors[i],'bold','center')
            r=metrics[m,'valid',k]
            l,u,z=[x+float(r[h])/high*202 for h in ['low','high','mean']]
            seg(l,y,u,y,colors[i],2)
            for xx in (l,u):seg(xx,y-4,xx,y+4,colors[i],1.2)
            fill(colors[i]);c.circle(z,H-y,3.5,fill=1,stroke=0)
figs[13]=intervals
for n,h in enumerate([150,111,192,142,126,131,146,150,150,146,222,147,142],1):
    H=h
    name='extension/figures/figure%02d'%n
    c=canvas.Canvas(name+'.pdf',pagesize=(511,h))
    figs[n]();c.showPage();c.save()
    subprocess.run(['pdftoppm','-singlefile','-png','-r','175',name+'.pdf',name],check=True)

H=842
c=canvas.Canvas('extension/report.pdf',pagesize=(W,H))
c.setTitle('面向中间代码优化的模糊测试与输入质量评价')
c.setAuthor('编译原理课程实验')
title(1,'01   /   ABSTRACT','面向中间代码优化的模糊测试')
txt(42,128,'覆盖率达到 100% 后，继续生成程序还能带来什么？',15,teal)
para(168,'本实验以自编三地址码优化器为对象，比较随机、变异、语法和优化感知四种输入生成方法。我们从合法性、计算结构、优化组合三个角度衡量语料质量，并用独立种子复核观察到的差异。')
rect(42,230,511,86,navy)
for i,(v,t) in enumerate([('52,500','原实验归档候选数'),('2,213,522','扩展实验候选数'),('7 × 20','配置数 × 新种子数')]):
    x=58+i*168
    txt(x,269,v,20,white,'bold');txt(x,293,t,9.3,'#CAECE6')
sub(354,'摘要')
para(382,'语法组平均在第 44 次尝试达到行与分支全覆盖，之后仍新增 17.9 种优化组合。新实验每轮同取 500 个合法程序，优化感知组的返回依赖链比语法组长 1.645 层，优化组合少 5.15 种。')
para(452,'这两个结果指向不同的测试目标。希望覆盖更多规则组合时，语法组更有优势。希望更多赋值参与返回值计算时，优化感知组更有优势。二者的激活率差异在多重检验校正后未达到 5% 显著性水平。')
cap(535,1,'原实验的语义检查路径，扩展实验只运行正常版本')
figure(1,546)
brief(717,'阅读顺序    第 2 至 7 页介绍语义模型、四组基线及回归。第 8 至 12 页分析归档语料。第 13 至 15 页报告新预算与消融实验。第 16 页汇总结论、限制与复现入口。')
c.showPage()
title(2,'02   /   SEMANTICS','正确性规范与测试边界')
sub(135,'可观察行为')
para(162,'输入 x、y 是只读的有符号 32 位整数。局部变量先定义后使用，允许覆盖。赋值先读右端，再改写左端。程序顺序执行，最后一条且仅一条 return 的值是唯一可观察结果。')
rect(42,209,511,54,pale)
txt(297,242,'Exec(P, (x, y))  =  Exec(O(P), (x, y))',14,teal,'mono','center')
para(292,'对每个合法程序 P，优化结果 O(P) 也必须合法。若出现未定义读，直接记为结构错误。否则逐点比较返回值。整数常量须在范围内，每次加、减、乘按模 2^32 回绕，再解释为有符号数。')
para(355,'表达式只含一个原子，或两个原子与一个二元运算符。原子为变量或整数字面量。排除除法、浮点、内存、函数调用、分支、循环与外部副作用。')
sub(417,'六类优化及其成立条件')
table(436,[['规则','示例或动作','必须满足的条件'],['常量折叠','3 + 5  →  8','两个操作数已知，使用相同溢出规则'],
['常量传播','a = 3 后代入 a','常量定义仍然有效'],['代数化简','a * 1  →  a','恒等式对全部 i32 成立，注意运算方向'],
['公共子表达式消除','再次计算 a + b 时复用结果','表达式相同，操作数和保存结果均未改写'],
['死代码消除','移除不再使用的赋值','写入值不活跃，求值无副作用且不会抛错'],
['复制传播','a = b 后用 b 替代 a','复制关系两端均未被重新定义']],[107,157,247],26,9.5)
sub(653,'实现与独立检查')
para(681,'先前向传播、折叠、化简并复用可用表达式，再逆向计算活跃变量。解释器以取模处理溢出，折叠器用掩码和符号位转换。12 个手算样例覆盖复制、重赋值、极值和回绕。题设示例化简为 return 16。')
txt(42,765,'理论参考    Cornell CS 4120  /  Dataflow analysis  ·  Redundancy elimination    [点击查看讲义]',9,teal)
c.linkURL('https://www.cs.cornell.edu/courses/cs4120/2026sp/notes/',(42,H-771,530,H-750))
c.showPage()

title(3,'03   /   PILOT & DESIGN','从预实验到优化感知生成')
sub(135,'先看三组基线')
para(163,'预实验采用种子 1700 至 1702，每组 3 轮，每轮 500 次。A 从固定语句槽位独立抽取符号，再随机替换一个词。B 对六个手写程序做 1 至 4 次删除、复制、换序或替换。C 按文法生成，并维护已定义变量集合。')
table(231,[['基线','合法数 / 1,500','激活率','除死代码外的激活率','检出率'],
['A  随机','15','100.0%','72.8%','5.6%'],['B  变异','585','86.8%','79.3%','66.7%'],['C  语法','1,500','97.9%','80.6%','88.9%']],[91,99,89,143,89],26)
para(364,'表中比率取三轮均值。A 的合法样本只有 15 个。C 中有 1,469 个程序发生变换，其中 260 个仅删除死代码，只有 50 个复用公共子表达式。C 三轮的行与分支覆盖均为 100%，但有两轮漏掉 M4。')
sub(447,'D 组如何生成程序    /    Optimization-Aware Fuzzing')
para(476,'等概率选取常量计算、常量重定义、恒等式、表达式复用、活跃变量更新或复制链。生成器随机换名、选择运算符、插入无关计算，并让目标值参与返回表达式。')
para(532,'在复用模板中，先算 c = a + b，再生成相同的表达式。约一半情况下在两次计算间写入 a、b 或 c。这样既测能否复用，也测何时必须放弃复用。生成器不查询优化器、缺陷编号或运行结果。')
sub(615,'正式对照协议')
para(644,'四组共享种子 8100 至 8107，逐轮轮换运行顺序，拒绝的样本也计入预算。每个程序至多 12 条赋值。合法程序在 12 组固定输入上比较，包含零、异号、相等值、极值和乘法回绕。')
para(715,'正式种子与预实验分离。D 在观察预实验后设计，人工缺陷集合保持不变。因此这是一项面向已知问题的实验改进，无法据此声称对新缺陷具有同等效果。',10,17,col=grey)
c.showPage()
title(4,'04   /   VALIDITY & COVERAGE','合法性与代码覆盖')
cap(133,2,'合法输入率，误差线为 8 轮样本标准差')
figure(2,150)
para(285,'A 的 12,000 次尝试中仅 123 个合法。B 的变异保持了语法，但换序、删除或替换可能破坏定义关系，最终有 4,653 个合法。C 与 D 都追踪变量定义，所有样本通过检查。',10.5,17)
cap(344,3,'优化器行覆盖随时间变化，取各轮前 200 毫秒的均值')
figure(3,353)
para(565,'按每毫秒已完成的候选程序累计覆盖。曲线接近顶端时会重叠。覆盖统计仅针对正常版优化函数中的 77 个可执行语句起始行及 22 个 if / elif 条件的 44 个真假出口，不含循环边与短路子条件。',9.6,15,col=grey)
table(625,[['组别','行覆盖','分支覆盖','规则覆盖','优化激活率','非单纯删死代码']]+[[m]+[datum(m,k) for k in ('line_cov','branch_cov','rule_cov','activation','non_dce_rate')] for m in M],[43,86,90,86,94,112],23,9.2)
txt(42,758,'优化激活率 R_opt = 至少发生一次变换的合法程序数 / 合法程序总数。表内为百分数的均值 ± 样本标准差。',9,grey)
txt(42,776,'规则覆盖率按每轮触发的规则种类数除以 6。最后一列要求至少触发一种死代码消除以外的规则。',9,grey)
c.showPage()

title(5,'05   /   ACTIVATION & COST','相同覆盖下的检出差异')
cap(132,4,'六类规则的触发频率，按每轮合法程序计，颜色越深表示比例越高')
figure(4,150)
para(316,'规则覆盖只问某条规则是否触发过。热力图进一步统计每条规则触发在哪些程序中，同一程序可计入多列。B 的公共子式复用比例最高，却没有检出 M4。能复用的正例与必须拒绝复用的反例都要测。',10.5,17)
cap(388,5,'植入缺陷检出率与每轮测试成本，左右两列分别取 8 轮均值')
figure(5,405)
table(553,[['组别','检出率（%）','首检（毫秒）','耗时（秒）','尝试数 / 秒','合法数 / 秒']]+[[m,datum(m,'detection'),datum(m,'first_ms',1),datum(m,'seconds',1,2),datum(m,'throughput',1,0),datum(m,'valid_per_sec',1,0)] for m in M],[43,91,98,90,97,92],24,9.1)
para(700,'检出率为每轮检出的版本数除以 6。计时含生成、解析、插桩、解释、六版比较与内存记录，排除初始化及写盘。A 有一轮未检出，首检均值只含其余 7 轮，其他组均为 8 轮。A 跳过大量无效输入，因此尝试吞吐量最高，合法吞吐量最低。',10,16,col=grey)
c.showPage()

title(6,'06   /   INTERPRETATION','哪些因素改变实验结论？')
sub(135,'逐项检查六个教学缺陷')
table(154,[['编号','单独植入的错误','A','B','C','D']]+[[f'M{i}',name]+[f"{round(stats[m,'M'+str(i)][0]*8)} / 8" for m in M] for i,name in enumerate([
    '常量减法交换操作数','重赋值后保留旧常量','把 0 - x 错化简为 x','重写右操作数后仍复用旧表达式',
    '逆向活跃性更新先加入使用再删除定义','复制源重写后仍保留复制关系'],1)],[50,233,57,57,57,57],25,9.6)
para(358,'表内为检出该版本的轮数。D 每轮都找到 M4，C 只在两轮中找到。若去掉 M4，C 和 D 对其余五项均为 100%。因此结果主要支持针对变量重定义的模板对这个具体问题有效。',10.5,17)
sub(430,'换一个预算或判定口径')
prefix=readfile('prefix')
def score(m,k,cut):
    a=next(r for r in prefix if r['method']==m and r['axis']==k and float(r['budget'])==cut)
    return f"{float(a['mean'])*100:.1f} ± {float(a['sd'])*100:.1f}"
table(449,[['组别','前 100 次','前 500 次','前 200 毫秒','仅计返回值差异']]+[[m,score(m,'attempts',100),score(m,'attempts',500),score(m,'seconds',.2),score(m,'value_only',1500)] for m in M],[51,110,110,112,128],23,9.6)
para(590,'以上均为事后分析，单位为百分数。前三列统计预算内已完成的程序。最后一列用完整预算，排除无效输出。D 对 M5 的 2,006 次命中全是未定义读，排除后 D 的检出率降至 83.3%，C 为 79.2%。',10.4,17)
sub(663,'更长的程序是否更有效？')
para(691,'按 1 至 4、5 至 8、9 至 12 条赋值分组，C 中能区别至少一个缺陷版的合法程序占比分别为 8.3%、19.7%、27.8%。B 在前两档却从 29.9% 降到 19.5%，且没有第三档样本。长度与生成方式、数据依赖同时变化，无法单独推断长度的因果效应。',10.5,17)
c.showPage()

title(7,'07   /   REPAIR & REPLAY','修复一次错误的表达式复用')
txt(42,129,'M4    /    D 组    /    种子 8100    /    第 10 个候选程序    /    x = 1，y = -1',10,teal)
rect(42,152,511,176,pale)
for j,(label,body) in enumerate([('原始程序',Path('tests/regression/M4.tac').read_text()),('错误版本的输出','c = y * x\nf = x * 2\nd = c - f\nreturn d * d')]):
    x=60+j*260
    txt(x,178,label,11,teal)
    for i,row in enumerate(body.splitlines()):txt(x,202+i*17,row,11,navy,'mono')
    txt(x,315,['返回 0','返回 9'][j],11,teal if not j else colors[1],'bold')
para(357,'第一次计算时，c 为 -1，f 为 2，故 d 为 -3。下一条赋值使 f 变成 -1，第二次计算 c - f 应得 0。M4 只对左操作数和结果变量做失效检查，导致 b 被替换成旧的 d，最终错误地计算了 (-3) × (-3)。')
sub(441,'修复条件')
rect(42,457,511,53,navy)
txt(56,479,'if dst == owner or dst == key[0] or dst == key[2]:',10.3,white,'mono')
txt(56,496,'    del available[key]',10.3,white,'mono')
para(540,'写入结果变量或任一操作数，都要删除可用表达式记录。自更新语句也不能把依赖旧值的表达式登记为新值可用。补丁见 docs/M4.patch，修复后的源码与正常版一致。',10.5,17)
table(600,[['归档数据','合法程序','程序与输入对','M4 修复前失败','修复后失败'],['预实验','2,100','25,200','1','0'],['正式实验','28,776','345,312','328','0']],[85,90,112,122,102],25,9.6)
para(705,'回放保留所有原始候选，包括被拒绝的程序。六个版本各归档一个真实反例，用 81 组输入回归。原有 11 个测试均通过。本实验未观察到正常版的自然缺陷，未覆盖控制流、别名或真实编译器。',10.5,17)
txt(42,772,'复核入口    README.md     /     results/repair.json     /     tests/regression/     /     lab/repair.py',9,grey)
c.showPage()
title(8,'STAGE 07   /   INPUT QUALITY','每秒有多少程序真正触发优化？')
para(135,'先对原实验全部 52,500 条记录做回放。预实验与正式实验的预算不同，分别输出结果。第 8 至 12 页只分析正式实验的 48,000 条记录，均沿用原计时，不把离线特征计算算入测试时间。')
cap(210,6,'有效输入吞吐量与优化激活吞吐量，按轮计算后取均值')
figure(6,230)
para(388,'把合法数与激活数分别除以该轮秒数可得两种吞吐量。B 每秒生成的合法输入最多，每秒约 657 个。只统计发生过变换的程序后，B 与 C 每秒都在 565 个左右。两者的差距远小于仅看合法输入时的差距。')
cap(471,7,'从生成到发生变换，四组分别累计 8 轮。条长按 12,000 次尝试归一化')
figure(7,493)
para(668,'A 的 5,056 个语法合法程序中只有 123 个通过静态检查。B 的语法通过率为 100%，仍有 7,347 个程序因变量定义等问题被拒绝。简单地增加候选数量，会放大这部分成本。')
txt(42,764,'判定顺序    语法检查 → 静态语义检查 → 至少一条规则激活。唯一率与熵在合法语料上另算。',9.4,grey)
c.showPage()

title(9,'STAGE 08   /   STRUCTURE','程序长短与返回值依赖是两件事')
cap(135,8,'赋值条数分布。横轴不计 return，纵轴为各组合法程序占比')
figure(8,152)
cap(335,9,'返回依赖深度分布。横轴为通往返回值的最长赋值链，最后一档为 6 层及以上')
figure(9,352)
para(536,'先为每个输入赋深度 0。每条赋值的深度等于其右端所读变量的最大深度加 1，无变量时记 1。重赋值时覆盖旧深度。返回语句取当前两端深度的最大值，因此未参与返回值的语句不会拉长依赖链。',10.5,17)
table(603,[['组别','赋值数','局部变量数','返回深度','算术式数','定义使用边','活跃峰值']]+[[m]+[f'{avg(m,k):.2f}' for k in ['length','variables','depth','expressions','def_use','live']] for m in M],[47,67,86,74,74,84,79],22,9.2)
para(742,'表内先求每轮均值。合并样本并固定长度为 5 条赋值后，C 的平均深度为 1.04（996 个），D 为 2.92（3,101 个）。在共同出现的 2 到 8 条各档，D 均更深。',9.8,15,col=grey)
c.showPage()

title(10,'STAGE 08   /   DIVERSITY','区分变量改名、结构变化与优化组合')
sub(134,'把局部变量按首次定义顺序统一编号')
para(163,'例如 a = x + y 与 m = x + y 后接各自的返回语句，统一写作 v0 = x + y 和 return v0。保留常量、输入名、运算方向、赋值顺序与重复定义。归一化只合并局部改名，不判断数学等价。')
table(228,[['组别','文本唯一率','结构唯一率','每轮结构数','每轮组合数','组合熵（bit）']]+[[m]+[f"{avg(m,k)*s:.2f}"+('%' if s==100 else '') for k,s in [('text_ratio',100),('form_ratio',100),('forms',1),('masks',1),('entropy',1)]] for m in M],[45,94,92,93,91,96],24,9.5)
para(378,'唯一率为去重数除以合法数，再取 8 轮平均。A 的唯一率很高，但每轮只有约 15 个合法程序。D 的文本接近全新，改名合并后每轮仍有约 47 个重复结构。',10.4,17)
cap(444,10,'八种常见优化组合的占比（%），按组汇总合法程序。列号是组合编码')
figure(10,466)
para(643,'每条规则只记本程序是否触发，按折叠 1、常量传播 2、化简 4、公共子式 8、死代码 16、复制传播 32 相加。52 表示化简、死代码和复制传播同时发生，0 表示无变换。64 种编码只是理论上限。',10.4,17)
brief(722,'C 的组合更多且分布更分散。D 中 52 和 48 两种组合合计约 38.1%。规则覆盖率即使同为 100%，不同方法生成的程序仍可能频繁触发不同的规则组合。')
c.showPage()

title(11,'STAGE 09   /   SATURATION','覆盖饱和后，语料仍在变化')
para(135,'把每轮第一次同时达到 77 行和 44 个条件出口全覆盖的时刻记作饱和点。统计此后首次出现的结构与组合。未达到饱和的轮次保留为空，不能把它们视为饱和后新增数为零。')
cap(208,11,'原实验三组可达饱和的曲线。每 5 次尝试取一次组内 8 轮均值')
figure(11,225)
table(478,[['组别','饱和轮数','90% 行 / 秒','全分支 / 秒','饱和序号','新增结构','新增组合']]+[[m,str(sum(r['method']==m and bool(r['both_i']) for r in quality))+' / 8']+[(f"{avg(m,k):.{d}f}" if any(r[k] for r in quality if r['method']==m) else '—') for k,d in [('line90_s',3),('branch100_s',3),('both_i',1),('new_forms',1),('new_masks',2)]] for m in M],[43,67,83,82,76,78,82],24,9)
para(624,'表中时间和序号取达到对应门槛的轮次均值。A 仅有 5 轮达到 90% 行覆盖。C 平均在第 43.9 次尝试达到双重全覆盖，随后仍新增 17.88 种组合，占其每轮最终组合数均值的约 56%。',10.5,17)
brief(715,'饱和点越早，剩余预算越多。这里能说明累计覆盖停止增长时仍会出现新组合。不同组饱和后的剩余尝试数不同，新增总量不能直接用于比较探索速度。')
c.showPage()

title(12,'STAGE 10   /   OFFLINE FEEDBACK','同一批程序，不同反馈能区分什么？')
para(134,'对每个合法程序单独清空行与分支计数器，记录本次执行经过的行集合、条件出口集合、规则种类数、六位组合、各规则触发次数和归一化结构。这里比较离线反馈信号的信息量，不改变生成顺序。')
rect(42,202,511,57,pale)
txt(297,236,'H(X) = −Σ p(x) log₂ p(x)       H(M | X) = H(M, X) − H(X)',12,teal,'regular','center')
para(288,'按一轮内的经验频率估算熵。一个类别独占时熵为 0，四个等频类别对应 2 bit。令 M 为优化组合，条件熵表示知道反馈 X 后仍有多少组合信息无法区分。',10.4,17)
fields=[('active','有无变换'),('rule_count','触发种数'),('mask','六位组合'),('counts','次数向量'),('lines','单例行集合'),('branches','单例分支集合'),('form','归一化结构')]
table(346,[['反馈 X','B 的熵','C 的熵','D 的熵','C 的类别数','C 的条件熵']]+[[t]+[f"{avg(m,'bits',signals,feature=k):.2f}" for m in 'BCD']+[f"{avg('C',h,signals,feature=k):.2f}" for h in ['categories','residual']] for k,t in fields],[114,65,65,65,100,102],23,9.5)
sub(570,'换一个种子，还会出现新类别吗？')
para(599,'每次留出一轮，用其余七轮建立类别集合，再统计留出轮中类别未见过的程序占比。C 的单例行集合有 19.71% 未见过，单例分支集合有 32.44% 未见过，六位组合为 0%。D 对应比例为 3.58%、4.55% 和 0.01%。',10.4,17)
para(683,'累计覆盖把所有程序的路径合并。单例集合保留了每个程序的执行差异。条件熵为 0 只表示样本内没有歧义，许多类别仅出现一次也会产生该结果。高熵本身不能证明反馈能改善在线生成效果。',10.4,17)
txt(42,769,'数据    extension/data/full/signals.csv    ·    extension/data/overlap.csv    ·    熵的单位为 bit。',9,grey)
c.showPage()
title(13,'STAGE 11   /   BUDGETS','三种预算下，怎样比较才公平？')
para(137,'扩展实验用种子 23100 至 23119 运行 7 个配置，轮换顺序，先预热。每条输入流截取三个前缀。每轮上限 80,000 次，140 条流的 420 个前缀全部达标。重叠前缀来自同一轮，不能当作独立重复。')
sub(213,'等尝试次数    /    5,000 个候选程序')
table(232,[['组别','合法数','发生变换数','结构数','组合数','耗时（秒）']]+[[m]+[val(m,k,'attempts',3 if k=='seconds' else 1) for k in ['valid','triggered','forms','masks','seconds']] for m in M],[46,87,103,89,82,104],23,9.6)
sub(386,'等合法数量    /    500 个通过静态检查的程序')
table(405,[['组别','所需尝试','激活率','结构唯一率','组合数','返回深度']]+[[m,val(m,'attempts',d=1),val(m,'activation',s=100)+'%',val(m,'form_ratio',s=100)+'%',val(m,'masks'),val(m,'depth')] for m in M],[46,105,88,100,84,88],23,9.6)
sub(559,'等时间    /    每轮前 0.5 秒内完成的候选程序')
table(578,[['组别','尝试数','合法数','结构数','组合数','激活数 / 秒']]+[[m]+[val(m,k,'time',1) for k in ['attempts','valid','forms','masks','activated_s']] for m in M],[46,99,90,91,82,103],23,9.6)
para(716,'等时下 D 生成的结构更多，C 的优化组合更多。三表均为 20 轮均值。计时包括生成、解析、正常版优化、12 组输入比较与内存记录，排除写盘、特征计算、插桩及教学缺陷版。短时间窗受调度影响，吞吐量与第 8 页口径不同。',9.8,15,col=grey)
c.showPage()

title(14,'STAGE 11   /   ABLATION','消融实验分离两个生成因素')
para(136,'以 C 的文法程序为 D0。因素 I 将中间位置的一条赋值改为原首操作数乘 1。因素 L 把 return 的首操作数改为最后赋值的目标。变换不额外消耗随机数，不改变程序长度。两个因素形成四种配置。')
table(204,[['配置','恒等式 I','返回连接 L','激活率','结构唯一率','组合数','返回深度']]+[[m if m!='C' else 'D0 = C','有' if m in ('D1','D3') else '无','有' if m in ('D2','D3') else '无',val(m,'activation',s=100)+'%',val(m,'form_ratio',s=100)+'%',val(m,'masks'),val(m,'depth')] for m in ('C','D1','D2','D3')],[68,66,78,74,90,66,69],25,9.3)
cap(366,12,'四配置的等合法样本比较。激活率、返回依赖深度及组合熵分别使用独立刻度')
figure(12,386)
sub(568,'强制命中一条规则的代价')
para(597,'D1 与 D3 都把激活率提高到 100%。与 D0 相比，D1 的平均组合数从 26.50 降为 18.60。固定插入恒等式改变了原来的表达式，也使每个程序至少存在一次折叠或化简机会。',10.5,17)
para(661,'单独接入返回依赖后，D2 的深度从 1.12 增至 2.06，激活率则降到 93.81%。返回值使用最后一条赋值后，这条赋值可能需要保留，从而减少单纯由死代码消除产生的激活。',10.5,17)
txt(42,761,'D 是原有六模板生成器。D3 是对 D0 同时应用两项改写，两组定义不同，不能用 D3 替代 D。',9.5,grey)
c.showPage()

title(15,'STAGE 11   /   INFERENCE','哪些差异能在重复试验中保持？')
cap(136,13,'每轮 500 个合法样本，点为 20 轮均值，线为均值的逐项 95% 置信区间')
figure(13,158)
para(332,'对同种子两种方法的轮均值作差，保留候选流之间的对应关系。表中区间按 19 个自由度的 t 分布计算。标准化效应量 dz 为差值均值除以差值样本标准差。相同种子不意味着 C 与 D 生成了同一批程序。',10.4,17)
def contrast(label,key,name,factor=1):
    r=contrasts[label,key]
    a,l,u,z,p=[float(r[k]) for k in ['mean','low','high','dz','holm']]
    return [name,f'{a*factor:+.3f}',f'[{l*factor:+.3f}, {u*factor:+.3f}]',f'{z:+.2f}',f'{p:.3f}' if p>=.001 else '< 0.001']
table(399,[['D 相对 C 的差值','均值差','95% 区间','效应量 dz','校正后 p']]+[contrast('D-C',k,lab,s) for k,lab,s in [('activation','激活率（百分点）',100),('form_ratio','结构唯一率（百分点）',100),('masks','组合数（种）',1),('entropy','组合熵（bit）',1),('depth','依赖深度（层）',1)]],[135,77,141,79,79],24,9.3)
para(574,'采用双侧配对 t 检验，按 Holm 方法对四组对比共 20 项检验统一校正。激活率的未校正区间未跨零，但校正后 p = 0.064，因此按 5% 阈值不能断言激活率有稳定差异。区间没有做同时覆盖校正。',10.4,17)
sub(654,'消融中的交互效应')
para(682,'用 D3 − D2 − D1 + D0 估计交互。组合熵的交互量为 −0.126 bit，校正后 p < 0.001。组合种数交互量为 −0.35 种，校正后 p = 0.445。类别数量与频率均匀程度反映不同现象。',10.4,17)
txt(42,765,'逐轮结果、均值、中位数、标准差、区间与全部检验见 trials.csv、summary.csv、contrasts.csv。',9.2,grey)
c.showPage()

title(16,'SYNTHESIS   /   REPRODUCTION','结论、局限与复现路径')
sub(135,'如何评价一次 Fuzzing 实验')
para(165,'第一，报告每秒合法数与激活数。仅看候选吞吐量会奖励大量提前终止的无效输入。第二，同时看结构唯一率、依赖深度和组合分布。语法生成与优化模板各有侧重。第三，即使累计覆盖达到上限，也应单独说明后续增加了哪些类别。')
sub(252,'适用范围')
para(282,'这项研究只覆盖自编的直线整数 IR。D 的设计使用了预实验观察，教学缺陷集合没有更换。新种子验证了输入分布的差异，不能证明对其他编译器或新缺陷同样有效。原实验的全部检出优势来自 M4。')
para(352,'归一化没有合并交换律等价程序。六位组合忽略了规则发生的次序与次数。有限样本的经验熵受样本量与分箱影响。统计以轮为单位，短时间窗的吞吐量受调度噪声影响。反馈环节仅做离线比较。')
sub(439,'如何复核')
rect(42,457,511,83,navy)
for j,s in enumerate(['python3 -m unittest -v','python3 -m extension.audit','python3 -m extension.statistics_lab']):
    txt(56,479+j*22,s,10,white,'mono')
para(567,'运行环境为 Linux、Python 3.12.3。新增 6 个测试与原有 11 个测试均通过。逐条复验 2,213,522 个候选，合法 963,575 个，检查 11,562,900 个程序与输入对，正常版未观察到语义差异。',10.3,16)
sub(642,'参考资料与数据来源')
for j,(name,link) in enumerate([
    ('[1]  Zeller 等    The Fuzzing Book  /  Grammar Coverage','https://www.fuzzingbook.org/html/GrammarCoverageFuzzer.html'),
    ('[2]  Cornell CS 4120    Dataflow Analysis & Redundancy Elimination','https://www.cs.cornell.edu/courses/cs4120/2026sp/notes/'),
    ('[3]  NIST/SEMATECH    Confidence Intervals for Differences Between Means','https://www.itl.nist.gov/div898/handbook/prc/section3/prc312.htm')]):
    y=669+23*j
    txt(42,y,name,9.3,teal);c.linkURL(link,(42,H-y-4,551,H-y+12))
para(745,'以上条目可点击。文法覆盖、数据流和统计区间分别参考 [1] 至 [3]。图 1 至 13 及所有数值均来自本项目，文件索引和复现实验命令见随附说明。',9.4,15,col=grey)
c.showPage()
c.save()
