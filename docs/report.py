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
    rect(42,32,18,4,teal)
    txt(69,38,'IR   /   COMPILER LAB',9,teal,'bold')
    txt(553,38,sec,9,grey,'bold','right')
    seg(42,52,553,52)
    txt(42,95,t,23,navy,'bold')
    seg(42,792,553,792)
    txt(42,813,'中间代码优化  /  语义保持性实验                                      2026.12.13',8.3,grey)
    txt(553,813,f'{i:02d}    /    07',9,teal,'bold','right')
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
    txt(42,y,'FIG. 0'+str(n),9,teal,'bold');txt(93,y,t,10.5,navy)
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
    txt(220,77,'固定版及 6 个单缺陷版',9,teal,'regular','center')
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
for n,h in enumerate([150,111,192,142,126],1):
    H=h
    name='docs/figures/figure'+str(n)
    c=canvas.Canvas(name+'.pdf',pagesize=(511,h))
    figs[n]();c.showPage();c.save()
    subprocess.run(['pdftoppm','-singlefile','-png','-r','190',name+'.pdf',name],check=True)

H=842
c=canvas.Canvas('docs/report.pdf',pagesize=(W,H))
c.setTitle('中间代码优化的模糊测试 | 教学三地址码实验')
title(1,'01   /   RESEARCH QUESTION','中间代码优化的模糊测试')
txt(42,126,'优化规则的适用条件，能否帮助测试程序暴露语义错误？',14,teal)
para(164,'我们实现了一个三地址码优化器，用同一解释器比较优化前后的返回值。四种生成方法各运行 8 轮。每轮给定 1,500 次生成机会，用 6 个单独植入缺陷的版本衡量检出能力。')
rect(42,220,511,97,navy)
for i,(v,t) in enumerate([('48,000','正式实验候选程序'),('28,776','通过静态检查的程序'),('345,312','修复后复验的程序与输入对')]):
    x=57+i*164
    txt(x,262,v,22,white,'bold');txt(x,289,t,9.6,'#CAECE6')
sub(355,'主要发现')
para(384,'语法组和优化感知组每轮都覆盖了全部行、条件分支和六类规则。前者仅在 2 轮发现公共子表达式失效问题，后者在 8 轮全部发现。两组总体缺陷检出率相差 12.5 个百分点，差异全部来自这一项。')
cap(467,1,'从候选程序到语义一致性判定')
figure(1,482)
para(666,'当操作数被重新赋值时，先前计算过的表达式可能失效。让旧值与新值一起影响返回值，可以把错误复用变成可观察的数值差异。',11)
para(735,'结论限于本实验的直线整数语言、输入向量和人工缺陷集。正常版本没有观察到语义差异。有限采样无法证明程序对所有输入都等价。',10,16,col=grey)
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
para(705,'回放保留所有原始候选，包括被拒绝的程序。六个版本各归档一个真实反例，用 81 组输入回归。11 个自动测试均通过。本实验未观察到正常版的自然缺陷，未覆盖控制流、别名或真实编译器。',10.5,17)
txt(42,772,'复核入口    README.md     /     results/repair.json     /     tests/regression/     /     lab/repair.py',9,grey)
c.showPage();c.save()
