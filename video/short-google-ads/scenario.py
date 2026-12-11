"""Scénario du short : phrases (temps issus de la voix MiniMax, reconnus par Whisper) + plans (zones de l'écran à zoomer)."""
NB = " "
# (texte affiché, début, fin) en secondes sur la voix
PHRASES = [
 ("Zéro impression.", 0.16, 2.80),
 ("Depuis deux jours, ma campagne Google Ads ne s'affiche plus.", 3.34, 5.46),
 ("Et pourtant, Google la dit « éligible ».", 6.30, 8.80),
 ("Alors j'ai demandé à Claude de trouver pourquoi.", 9.92, 12.26),
 ("Et j'ai tout filmé.", 12.94, 13.62),
 ("D'abord, l'enquête, sans rien modifier.", 14.68, 17.32),
 ("Côté notifications : le suivi avancé des conversions ne fonctionne pas.", 18.12, 22.02),
 ("Côté facturation : rien d'anormal.", 22.48, 24.12),
 ("Puis il ouvre l'historique des modifications.", 24.94, 27.64),
 ("Et là, tout s'éclaire.", 28.60, 29.74),
 ("Mercredi soir, la recommandation « CPA cible » avait été appliquée.", 30.76, 35.78),
 ("Fini le CPC manuel, place aux enchères automatiques,", 36.54, 39.36),
 (f"avec une cible à 20{NB}€.", 39.92, 41.22),
 ("Mais dans les réglages, surprise :", 42.12, 43.98),
 (f"la cible était à 2{NB}€.", 44.44, 45.68),
 (f"2{NB}€ par conversion,", 46.80, 47.98),
 (f"quand un seul clic coûte environ 1,70{NB}€.", 48.34, 51.10),
 ("Autant dire que Google ne pouvait presque plus enchérir.", 52.12, 55.36),
 ("Claude m'explique, puis attend mon accord avant de toucher aux réglages.", 56.50, 59.82),
 ("Je dis oui.", 60.74, 61.54),
 ("Retour au CPC manuel : c'est de nouveau moi qui fixe les enchères.", 62.38, 66.94),
 ("Les impressions vont-elles revenir ?", 68.08, 69.80),
 ("Réponse dans les prochains jours.", 70.76, 71.92),
 ("Abonnez-vous pour voir la suite.", 72.40, 73.60),
 ("La leçon : n'appliquez jamais une recommandation Google sans la comprendre.", 74.72, 78.72),
 ("Votre campagne ne diffuse plus ?", 79.78, 81.42),
 ("Écrivez « DIAGNOSTIC » en commentaire,", 82.30, 84.76),
 ("et partagez à quelqu'un qui fait de la pub sur Google.", 85.32, 87.48),
]
HIGHLIGHT = {"Zéro", "impression.", "CPA", "éligible", "éligible».", f"20{NB}€.", f"2{NB}€.", f"2{NB}€", f"1,70{NB}€.", "oui.", "DIAGNOSTIC", "jamais"}
DURATION = 88.6
# chapitres (début, libellé)
CHAPTERS = [(0, "LE PROBLÈME"), (14.15, "L'ENQUÊTE"), (30.25, "LA CAUSE"), (55.94, "LA CORRECTION"), (70.28, "LA SUITE"), (74.16, "LA LEÇON"), (81.86, "À TOI")]

# Plans : (t0, t1, src_a, src_b, cam_début(cx,cy,w), cam_fin, repères, flous, options)
# repères : ("rect"|"ring", x0,y0,x1,y1, t_début)  — coordonnées dans la vidéo source 1920×1080
S = []
def seg(t0, t1, a, b, c0, c1=None, marks=(), blurs=(), **kw):
    S.append(dict(t0=t0, t1=t1, a=a, b=b, c0=c0, c1=c1 or c0, marks=list(marks), blurs=list(blurs), **kw))
BILLING_BLUR = (150, 400, 1430, 1015)
MAIL_BLUR = (195, 520, 495, 1012)
seg(0.00, 3.10, 0.8, 3.9, (780, 560, 1000), (1000, 620, 780), marks=[("ring", 1060, 600, 1300, 800, 0.9)], hook=True)
seg(3.10, 5.90, 4.0, 6.8, (720, 430, 800), (800, 560, 1000), marks=[("rect", 395, 340, 625, 472, 3.5)])
seg(5.90, 9.20, 5.0, 8.3, (440, 255, 680), (440, 255, 560), marks=[("ring", 245, 215, 415, 295, 6.5)])
seg(9.20, 11.60, 5.0, 8.4, (1690, 850, 520), (1690, 800, 520))
seg(11.60, 14.15, 19.0, 23.0, (1690, 470, 520), (1690, 520, 520))
seg(14.15, 17.72, 18.0, 30.0, (900, 560, 1030))
seg(17.72, 22.25, 33.0, 45.0, (1110, 520, 700), (1110, 650, 640), marks=[("rect", 858, 628, 1352, 882, 19.2)])
seg(22.25, 24.53, 60.0, 67.0, (780, 640, 1000), blurs=[BILLING_BLUR])
seg(24.53, 28.12, 83.0, 96.0, (780, 560, 1030), blurs=[MAIL_BLUR])
seg(28.12, 30.25, 100.0, 102.2, (1000, 620, 860), (1000, 610, 760), blurs=[MAIL_BLUR])
seg(30.25, 36.16, 104.5, 108.0, (1000, 640, 720), marks=[("rect", 668, 540, 925, 590, 33.0)], blurs=[MAIL_BLUR])
seg(36.16, 39.64, 105.0, 108.0, (1000, 700, 720), marks=[("rect", 690, 690, 935, 768, 36.3)], blurs=[MAIL_BLUR])
seg(39.64, 41.67, 106.0, 108.0, (1000, 660, 640), marks=[("rect", 690, 632, 935, 682, 39.7)], blurs=[MAIL_BLUR])
seg(41.67, 44.21, 211.0, 214.0, (700, 700, 820), (760, 740, 760))
seg(44.21, 46.24, 213.0, 215.5, (950, 746, 640), marks=[("rect", 1098, 730, 1268, 764, 44.4)], badge=True)
seg(46.24, 48.16, 224.0, 227.0, (930, 700, 640), marks=[("rect", 850, 738, 1008, 792, 46.4)], badge=True)
seg(48.16, 51.61, 115.0, 118.0, (400, 520, 580), marks=[("rect", 150, 418, 372, 562, 48.9)], badge=True)
seg(51.61, 55.94, 227.0, 236.0, (930, 700, 700), badge=True)
seg(55.94, 60.28, 187.0, 196.0, (1690, 430, 520), (1690, 600, 520))
seg(60.28, 61.96, 203.5, 205.5, (1700, 330, 520), (1700, 420, 520))
seg(61.96, 67.51, 247.0, 267.0, (1000, 640, 900), (1000, 620, 760), marks=[("rect", 590, 578, 1385, 660, 65.4)])
seg(67.51, 70.28, 272.0, 275.0, (760, 700, 1000))
seg(70.28, 74.16, 336.0, 340.0, (760, 640, 1000), tosee=True)
seg(74.16, 79.25, 347.0, 352.0, (1690, 520, 520), dim=True, lesson=True)
seg(79.25, 81.86, 1.0, 3.0, (900, 600, 1000), marks=[("ring", 1060, 600, 1300, 800, 79.5)])
seg(81.86, 88.60, 2.0, 8.0, (900, 600, 1000), dim=True, cta=True)
