"""Yeniden kullanilabilir gercekci 3D modeller (gercekci.py motoru icin; birim metre, y yukari).

santral.py : PWR koruma kabi (silindir + kubbe), BWR koruma kabi (Mark I benzeri reaktor binasi), turbin binasi,
             yardimci bina, dogal cekisli hiperbolik sogutma kulesi (X kolonlu taban, havuz), sivic sahasi
             direkleri, aydinlatma diregi, cit, yol, insan figuru, arac (otomobil, kamyonet), depo tanki
ekipman.py : turbin-jenerator, pompa, vana, kontrol cubugu kumesi, yakit havuzu, kuru depolama kabi
yakit.py   : pelet, yakit cubugu (kesitli), 17x17 PWR yakit demeti, reaktor kabi (kesitli) ve 193 demetlik cekirdek
kapan.py   : fare kapani (ahsap taban, tel cene, yay, tetik), ping-pong topu, masa, oda (zemin, duvar, pencere)
arsiv.py   : arsiv odasi (metal raf, karton kutu, masa, masa lambasi, kart)
atom.py    : gercek nukleon sayili cekirdek kumeleri (U-235, U-236, Rb-93, Cs-140, U-238), notron, proton
arka.py    : (2026-11-29) tam ekran arka plan gecisi yardimcilari (S.arka / S.on_cizim kancalari, 128^3 gurultu hacmi)
bulut.py   : hacimsel bulut denizi + irtifaya gore gok (ray-marching)
dunya.py   : prosedurel gercekci Dunya (kita, biyom, okyanus, bulut, atmosfer, sehir isiklari, yildiz), manyetik alan
kozmik.py  : kozmik isin hava saganagi yan kesiti (benzetim + serit izler + irtifa olcegi)
ucak.py    : genel genis govdeli cift motorlu yolcu ucagi (logo / firma yok)
Kaynak tarifleri: bolum-02/kaynaklar.md ("3D modellerin dayandigi tarifler").
"""
