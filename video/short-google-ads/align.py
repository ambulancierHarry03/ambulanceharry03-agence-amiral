"""Cale les phrases du script sur les silences de la voix MiniMax (sans reconnaissance vocale).
Sortie : timings.json = début/fin de chaque bloc du script (borné par les pauses <#x#>)."""
import re, json, subprocess, sys
import numpy as np
WAV = sys.argv[1]; OUT = sys.argv[2]
CHUNKS = [  # texte dit à voix haute (pour compter les caractères)
 "Zéro impression.",
 "Depuis deux jours, ma campagne Google Ads ne s'affiche plus.",
 "Et pourtant, Google la dit éligible.",
 "Alors j'ai demandé à Claude de trouver pourquoi. Et j'ai tout filmé.",
 "D'abord, l'enquête, sans rien modifier.",
 "Côté notifications : le suivi avancé des conversions ne fonctionne pas. Côté facturation : rien d'anormal.",
 "Puis il ouvre l'historique des modifications.",
 "Et là, tout s'éclaire.",
 "Mercredi soir, la recommandation C P A cible avait été appliquée. Fini le C P C manuel, place aux enchères automatiques, avec une cible à vingt euros.",
 "Mais dans les réglages, surprise : la cible était à deux euros.",
 "Deux euros par conversion, quand un seul clic coûte environ un euro soixante-dix.",
 "Autant dire que Google ne pouvait presque plus enchérir.",
 "Claude m'explique, puis attend mon accord avant de toucher aux réglages.",
 "Je dis oui.",
 "Retour au C P C manuel : c'est de nouveau moi qui fixe les enchères.",
 "Les impressions vont-elles revenir ?",
 "Réponse dans les prochains jours. Abonnez-vous pour voir la suite.",
 "La leçon : n'appliquez jamais une recommandation Google sans la comprendre.",
 "Votre campagne ne diffuse plus ?",
 "Écrivez DIAGNOSTIC en commentaire, et partagez à quelqu'un qui fait de la pub sur Google.",
]
PAUSE = [.5,.3,.6,.6,.3,.3,.4,.5,.4,.6,.4,.6,.3,.3,.6,.4,.6,.5,.3]  # pause après chaque bloc (sauf le dernier)
r = subprocess.run(["ffmpeg","-i",WAV,"-af","silencedetect=noise=-36dB:d=0.18","-f","null","-"],capture_output=True,text=True).stderr
dur = float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", r).expand(r"\1 \2 \3").split().__class__ and 0) if False else None
m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r); D = int(m[1])*3600+int(m[2])*60+float(m[3])
st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r)]
en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
sil = list(zip(st, en + [D]*(len(st)-len(en))))
lead = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
tail = sil[-1][0] if sil and sil[-1][1] >= D-0.05 else D
inner = [(a,b) for a,b in sil if a > lead+0.05 and b < tail-0.05]
v0, v1 = lead, tail
# coordonnée "temps de parole" de chaque silence
def sp(t):  # parole cumulée avant t
    s = 0.0; p = v0
    for a,b in inner:
        if a >= t: break
        s += a-p; p = b
    return s + max(0, t-p) if t > p else s
total = sp(v1)
w = np.array([len(c) for c in CHUNKS], float); cum = np.cumsum(w)/w.sum()
K = len(CHUNKS)-1
rate = w.sum()/total
cand = [(a,b,sp(a),b-a) for a,b in inner]
n = len(cand)
INF = 1e18
def chunk_cost(k, c0, c1):
    exp = w[k]/rate; d = c1-c0
    return ((d-exp)/(0.14*exp+0.25))**2
# DP : choisir K silences croissants ; coût = écart durée de chaque bloc + pénalité de silence trop court
cost = np.full((K,n), INF); back = np.full((K,n), -1)
def gap_pen(k,j):
    g = cand[j][3]
    return 3.0*max(0.0, (PAUSE[k]*0.7 - g))**2 / 0.04 + 0.8*max(0.0, 0.35-g)
for j in range(n): cost[0,j] = chunk_cost(0, 0.0, cand[j][2]) + gap_pen(0,j)
for k in range(1,K):
    for j in range(n):
        best=INF; bj=-1
        for i in range(j):
            if cost[k-1,i] >= INF: continue
            c = cost[k-1,i] + chunk_cost(k, cand[i][2], cand[j][2])
            if c < best: best=c; bj=i
        if bj>=0: cost[k,j] = best + gap_pen(k,j); back[k,j]=bj
fin = [(cost[K-1,j] + chunk_cost(K, cand[j][2], total), j) for j in range(n) if cost[K-1,j]<INF]
j = min(fin)[1]; path=[j]
for k in range(K-1,0,-1): j = back[k,j]; path.append(j)
path = path[::-1]
bounds = [cand[j][:2] for j in path]
chunks=[]; t=v0
for k in range(K+1):
    end = bounds[k][0] if k<K else v1
    chunks.append({"i":k+1,"text":CHUNKS[k],"start":round(t,3),"end":round(end,3)})
    if k<K: t = bounds[k][1]
json.dump({"duration":D,"voice_start":v0,"voice_end":v1,"chunks":chunks}, open(OUT,"w"), ensure_ascii=False, indent=1)
for c in chunks: print("%2d %6.2f–%6.2f (%4.1fs, %3d car) %s"%(c["i"],c["start"],c["end"],c["end"]-c["start"],len(c["text"]),c["text"][:48]))
print("durée",D,"voix",v0,v1)
