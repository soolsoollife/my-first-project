import sys, json, math, datetime as dt
sys.path.insert(0,'/tmp/claude-0/s/924465123851/scratchpad/pylib')
import ephem
from zoneinfo import ZoneInfo
SEOUL=ZoneInfo('Asia/Seoul'); UTC=dt.timezone.utc
E0=dt.datetime(1900,1,1)
def sunlon(d):
    s=ephem.Sun(); s.compute(d)
    return math.degrees(ephem.Ecliptic(ephem.Equatorial(s.g_ra,s.g_dec,epoch=d),epoch=d).lon)
def find_lon(L, guess):  # guess ephem.Date
    a=ephem.Date(guess-20); b=ephem.Date(guess+20)
    f=lambda t: ((sunlon(ephem.Date(t))-L+180)%360)-180
    fa=f(a)
    for _ in range(60):
        m=(a+b)/2; fm=f(m)
        if (fa<0)==(fm<0): a,fa=m,fm
        else: b=m
    return ephem.Date((a+b)/2)
def approx(year,L):  # approximate date of longitude L in given calendar year
    days=((L-280)%360)/360*365.2422   # 280 ~ Jan 1
    return ephem.Date(dt.datetime(year,1,1))+days
def to_utc(d): return ephem.Date(d).datetime().replace(tzinfo=UTC)
def std_off(t):  # standard (no DST) offset at utc time t, minutes
    l=t.astimezone(SEOUL); return int((l.utcoffset()-l.dst()).total_seconds()//60)
def ldaynum(t):  # local standard date day number
    l=(t+dt.timedelta(minutes=std_off(t))).replace(tzinfo=None)
    return (l-E0).days
def umin(t): return round((t-dt.datetime(1970,1,1,tzinfo=UTC)).total_seconds()/60)
# 1. 절 times (UTC minutes since 1970) years 1899..2101; order per year starting 소한(285) Jan, 입춘(315)...
JEOL=[285,315,345,15,45,75,105,135,165,195,225,255]
jeol=[]
for y in range(1899,2102):
    for L in JEOL: jeol.append(umin(to_utc(find_lon(L,approx(y,L)))))
# 2. lunar months
nm=[]; d=ephem.Date(dt.datetime(1898,11,1))
while True:
    d=ephem.next_new_moon(d+0.5)
    if d>ephem.Date(dt.datetime(2102,3,1)): break
    nm.append(ldaynum(to_utc(d)))
nm=sorted(set(nm))
zq={}  # daynum of each 중기 by (year, L)
def zdays(y):
    out=[]
    for L in range(0,360,30):
        out.append(ldaynum(to_utc(find_lon(L,approx(y,L)))))
    return out
Z=[]
for y in range(1898,2103): Z+=zdays(y)
Z=sorted(Z)
def has_z(i): return any(nm[i]<=z<nm[i+1] for z in Z)
def month_of(day):
    for i in range(len(nm)-1):
        if nm[i]<=day<nm[i+1]: return i
months=[]  # (startday, lyear, month, leap)
for y in range(1899,2102):
    w0=ldaynum(to_utc(find_lon(270,approx(y-1,270)))); w1=ldaynum(to_utc(find_lon(270,approx(y,270))))
    i0=month_of(w0); i1=month_of(w1)
    leapyear=(i1-i0)==13; m=11; leapdone=False
    for i in range(i0,i1):
        if i>i0 and leapyear and not leapdone and not has_z(i):
            leapdone=True; months.append((nm[i], y if m<11 else y-1, m, 1) if False else (nm[i], None, m, 1)); continue
        if i>i0: m=m%12+1
        months.append((nm[i],None,m,0))
# assign lunar year: month 1 starts a new year
out=[]; ly=None
for s,_,m,lp in sorted(set(months)):
    d0=E0+dt.timedelta(days=s)
    if m==1 and not lp: ly=d0.year
    if ly is None: continue
    out.append([s,ly,m,lp])
out=[x for x in out if 1900<=x[1]<=2100]
# 3. Seoul offset changes: [utc_min_start, total_offset_min]
tr=[]; t=dt.datetime(1899,1,1,tzinfo=UTC); prev=None
while t<dt.datetime(2000,1,1,tzinfo=UTC):
    o=int(t.astimezone(SEOUL).utcoffset().total_seconds()//60)
    if o!=prev:
        lo=t-dt.timedelta(minutes=30)
        while (t-lo).total_seconds()>60:
            m=lo+(t-lo)/2
            if int(m.astimezone(SEOUL).utcoffset().total_seconds()//60)==o: t=m
            else: lo=m
        tr.append([umin(t),o]); prev=o
    t+=dt.timedelta(minutes=30)
json.dump({"jeol":jeol,"lunar":out,"tz":tr},open('/home/user/manse/data.json','w'),separators=(',',':'))
print(len(jeol),len(out),tr)
