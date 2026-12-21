# Cablaggio e alimentazione: problemi aperti, differenze con RoboRacer, cosa comprare

Stato: 21 dicembre 2026. Scritto prima del primo test a casa. Il BOM controllato è `BOM Rally Orin Nano 12-11-2026[34].xlsx` (18 dic), identico per righe e link a `hardware/bom/master_bom.xlsx`.

## Come leggere questo documento

- **Procedura RoboRacer** = la guida di costruzione ufficiale: [Putting it all together](https://f1tenth.readthedocs.io/en/main/getting_started/build_car/all_together.html), [Upper Level Chassis](https://f1tenth.readthedocs.io/en/main/getting_started/build_car/upper_level_chassis.html), [Autonomy Elements](https://f1tenth.readthedocs.io/en/main/getting_started/build_car/autonomy_elements.html). Non esiste una pagina `roboracer.ai/build` (404). La guida è scritta per **Traxxas Slash 4x4 + Jetson Xavier NX + LiDAR Hokuyo**. Noi abbiamo **Traxxas Rally VXL + Jetson Orin Nano Super (kit Yahboom) + Orbbec SL450**: è da qui che nascono quasi tutte le differenze.
- **Powerboard**: manuale e file Ambimat della scheda AE170 V02.04 ([specifiche](https://roboracer.ambimat.com/specifications.html), [resource](https://roboracer.ambimat.com/resource.html), PDF e BOM del PCB scaricati dal sito Ambimat).
- Ogni problema ha una etichetta di ambito:
  - **[TEST]** = serve solo per il test a casa (Jetson + SL450 + Gemini + pad, senza auto).
  - **[AUTO]** = serve solo per l'auto finale (powerboard, VESC, batteria, motore).
  - **[ENTRAMBI]** = vale per tutti e due.
- Ogni dato ha una di queste etichette: **(verificato)** letto su una fonte, **(da verificare)** dedotto o non confermato.

## Riepilogo

| # | Problema | Ambito | Gravità |
|---|---|---|---|
| P01 | Alimentazione dell'SL450 | ENTRAMBI | Alta: il test non parte senza |
| P02 | Alimentazione del Jetson: 19 V, non 12 V | ENTRAMBI | Alta |
| P03 | Il cavo "Barrel Jack to Pigtail" è un cavo maschio-maschio da 2 A | AUTO | Media |
| P04 | Batteria → powerboard e batteria → VESC: manca il collegamento | AUTO | Alta |
| P05 | Nessun fusibile sulla batteria né sulla powerboard | AUTO | Alta (sicurezza) |
| P06 | Allarme tensione LiPo e cut-off della VESC | AUTO | Media |
| P07 | Il caricabatterie non ha il cavo EC5 | AUTO | Media |
| P08 | Uscita video: solo DisplayPort; il dummy plug non basta | TEST (e debug AUTO) | Alta |
| P09 | Wi-Fi e antenne: le Superbat non sono adatte | ENTRAMBI | Media |
| P10 | Flash di JetPack 7.2.1 sul kit Yahboom | ENTRAMBI | Alta |
| P11 | Il Jetson è un kit Yahboom, non NVIDIA | ENTRAMBI | Media |
| P12 | Cavi USB, camera e joystick | TEST | Bassa |
| P13 | Piano di montaggio e supporti non nel BOM | AUTO | Alta |
| P14 | Documentazione del repo da correggere | ENTRAMBI | Bassa |

---

## P01. Alimentazione dell'SL450

**Problema in generale.** Vale sempre, sia al banco sia sull'auto: l'SL450 ha un cavo suo a 9–28 V e nessuna porta della powerboard o del Jetson lo alimenta. Cambia solo la sorgente (alimentatore 12 V sul banco, morsetto 12 V della powerboard sull'auto).

**Differenza con RoboRacer.** La guida usa il Hokuyo UST-10LX a 12 V. Fili marrone (+) e blu (GND) vanno in un morsetto 12 V della powerboard, con l'avvertenza "DO NOT MIX THESE UP". Nel manuale Ambimat la powerboard ha anche un connettore dedicato per il Hokuyo (header JST a 6 pin). L'SL450 invece ha un cavo suo (**verificato**, [datasheet Orbbec V1.2](https://new-orbbec3d-s3.s3.amazonaws.com/wp-content/uploads/2025/03/11032220/Orbbec-Pulsar-Series-SL450-Datasheet-V1.2.pdf), sezione 3.2):
- cavo a 4 fili: rosso = alimentazione +, nero = GND, blu = GPS_PPS (3,3 V TTL), bianco = Sync (open-drain);
- tensione di ingresso **9–28 V DC**; consumo tipico sotto 3 W, massimo sotto 5 W; per il primo avvio Orbbec consiglia 24 V / 1 A;
- il cavo termina con un connettore FHG, oppure con fili nudi (il vostro ha il connettore);
- l'Ethernet è un cavo RJ45 femmina lungo 0,58 m, già attaccato all'involucro.

**Perché è un problema.**
- Il header a 6 pin della powerboard è per il Hokuyo e non c'entra con l'SL450.
- Il Jetson **non può** alimentare la LiDAR: l'SL450 non ha USB.
- Nel BOM non c'è un connettore per il cavo FHG, né un alimentatore per il banco.
- Se invertite rosso e nero, o toccate blu e bianco ai 12 V, rischiate la LiDAR (590 € circa nel BOM, "LOW STOCK").
- Sul banco, senza powerboard, la LiDAR non ha da dove prendere corrente.

**Ambito.** [ENTRAMBI]. Sul banco serve un alimentatore. Sull'auto basta un morsetto 12 V della powerboard.

**Come risolverlo.**
1. Tagliate il connettore FHG e spelate rosso e nero. Isolate blu e bianco separatamente (guaina o nastro): non vanno collegati.
2. Sul banco: alimentatore da banco o adattatore DC a 12 V, minimo 1 A, sui fili rosso (+) e nero (GND). Verificate la polarità col multimetro **prima** di collegare.
3. Sull'auto: rosso e nero nel morsetto a vite da 3,5 mm di una delle uscite 12 V della powerboard (massimo 1 A per uscita, 2 A in totale: la LiDAR ne usa circa 0,4).
4. Ethernet: il cavo da 3 m del BOM va alla femmina da 0,58 m e poi al Jetson. IP di fabbrica dell'SL450: 192.168.1.100, porta UDP 2228 (**verificato**). Sul Jetson IP statico `192.168.1.x/24`, per esempio `.10`.

**Da comprare.** Niente per l'SL450. (Se volete mantenere il connettore FHG, servirebbe quello accoppiato: non necessario.)

**Da recuperare in lab.** Alimentatore da banco o adattatore 12 V / 1 A con cavetti, cacciavite piccolo, spelafili.

---

## P02. Alimentazione del Jetson: 19 V, non 12 V

**Problema solo in un caso specifico.** Succede solo se si segue la guida alla lettera, cioè con il Jetson a 12 V. Con l'alimentatore Yahboom a 19 V sul banco, o con J7 a 19 V sull'auto, il problema non c'è. Resta aperto solo il range di ingresso DC della carrier Yahboom, che è **da verificare**.

**Differenza con RoboRacer.** La guida alimenta il Xavier NX dal jack: "barrel jack to pigtail", un filo a GND e uno al morsetto **12 V**, centro del jack positivo. La powerboard V02.04 ha invece **un'uscita DC a 19 V (J7)** pensata per il Jetson Orin Nano (**verificato**: manuale Ambimat e datasheet v2024.1):

| Uscita | Corrente massima (totale sul ramo) |
|---|---|
| 19 V (J7, jack 2,5×5,5) | 4 A |
| 12 V (J1, J2, J5, J6) | 2 A, 1 A per uscita |
| 5 V (J3, J4) | 1 A |

L'alimentatore del kit Yahboom è 19 V / 2,37 A con spina 5,5×2,5 (**verificato**, [listino Yahboom](https://www.yahboom.store/products/jetson-power-supply) tramite ricerca). Il kit NVIDIA ha anch'esso un alimentatore da 19 V.

**Perché è un problema.**
- Chi segue la guida alla lettera porta il Jetson a 12 V: l'Orin Nano Super in modalità 25 W è pensato per 19 V, e il range di ingresso della carrier Yahboom **non è documentato** (**da verificare**).
- Il J7 è un jack femmina. Per arrivare al Jetson serve un cavo **maschio-maschio** 5,5×2,5, non un pigtail (vedi P03).
- Il kit Yahboom è "consistent with the official NVIDIA carrier board" ([GitHub Yahboom](https://github.com/YahboomTechnology/Jetson-ORIN-NANO-SUPER)), ma il range di tensione non è scritto.

**Ambito.** [ENTRAMBI]. Sul banco il Jetson va con il suo alimentatore 19 V. Sull'auto va dal J7.

**Come risolverlo.**
1. Banco: alimentatore del kit Yahboom (19 V) direttamente nel Jetson.
2. Auto: J7 → cavo DC maschio-maschio 5,5×2,5 → Jetson.
3. Prima di collegare il Jetson, con la powerboard accesa, **misurate J7 con il multimetro: devono essere 19 V.**
4. Controllate la scritta vicino al jack sulla carrier Yahboom per il range di ingresso.

**Da comprare.** Niente.

**Da recuperare in lab.** Alimentatore 19 V (nella scatola Yahboom, se non ce l'avete già), multimetro.

---

## P03. Il cavo "Barrel Jack to Pigtail" è un cavo maschio-maschio da 2 A

**Problema in generale, ma solo sull'auto.** Il prodotto linkato non corrisponde al nome della riga del BOM, sempre. È però un cavo utile per J7 → Jetson. Sul banco non serve.

**Differenza con RoboRacer.** La guida usa un "barrel jack to pigtail": una spina da un lato e fili nudi dall'altro, che si avvitano nel morsetto 12 V. Il BOM ha una riga con questo nome (qty 1, 18,99 €, nota "You will only need one"), ma il prodotto linkato è un **cavo DC 5525 maschio-maschio** (2 pezzi, spirale 0,25–0,8 m, "corrente massima non superiore a 2 A", dichiarato per apparecchi 0–12 V).

**Perché è un problema.**
- Non ha fili nudi: non è un pigtail.
- È usabile (anzi utile) per J7 → Jetson: a 19 V e 25 W sono circa 1,3 A, sotto i 2 A, ma con picchi vicini al limite. La sezione dei fili non è dichiarata (**da verificare**).
- Non è adatto a portare la batteria alla powerboard: qui passano circa 3–4 A a 11 V.
- Se lo tagliate per farne un pigtail, il filo sottile scalderebbe.

**Ambito.** [AUTO]. Sul banco non serve (a meno di provare anche la powerboard, P02).

**Come risolverlo.** Usate il cavo maschio-maschio **solo** per J7 → Jetson. Per la batteria usate il percorso di P04.

**Da comprare.** Niente (sul cavo). Ne avete 2: un secondo come scorta.

**Da recuperare in lab.** 1 cavo DC maschio-maschio, se volete provare la powerboard a casa.

---

## P04. Batteria → powerboard e batteria → VESC: il collegamento non è nel BOM

**Problema in generale, ma solo sull'auto.** Nel BOM manca sempre un cavo batteria → VESC e batteria → powerboard. Quello che dipende dal caso è la scelta tra le strade A e B e il genere dei connettori, da verificare sui pezzi.

**Differenza con RoboRacer.**
- La guida: "charge adapter" più "TRX to XT90 adapter" dalla batteria Traxxas alla VESC. **Non dice come la powerboard riceva la batteria** e non cita il balance plug (**verificato**: assente nelle pagine lette).
- Il [wiring guide Ambimat](https://roboracer.ambimat.com/files/roboracer-pdu-wiring-connection-guide.pdf): un **cavo a Y** fatto in casa con tre estremità: spina DC 5,5×2,5 verso la powerboard (ingresso J10), XT90 femmina verso la VESC, connettore opposto a quello della batteria (XT60 nell'esempio).
- La powerboard accetta anche la batteria sul **J9**, un header **JST-XH a 4 posizioni** (codice B4B-XH-A nel BOM del PCB): è la presa di un balance plug a 3S (**verificato** dal BOM del PCB; l'uso come ingresso di potenza è **da verificare**).
- Le nostre batterie Zeee hanno il connettore **EC5** (**verificato**, listing Amazon). La Traxxas Rally ha il connettore TRX, ma la batteria originale non la usiamo.

**Perché è un problema.**
- Il BOM non ha nessun cavo che unisca EC5 → XT90 (VESC) né EC5 → powerboard. Il TDD lo segna aperto come T-11.
- La VESC prende la batteria direttamente, **non dalla powerboard** (**verificato**, Ambimat): serve quindi una derivazione.
- Dalla scatola della VESC avete una XT90 maschio sciolta e 10 cm di cavo rosso e nero, ma non so se la presa della VESC sia maschio o femmina (**da verificare sul pezzo**).
- Il balance plug su J9 è pensato per leggere le tensioni: i fili da 22 AWG e i contatti XH (circa 3 A) sono al limite per 35 W a 11 V (**da verificare con Ambimat**).
- Inversioni di polarità: la guida avverte "Fire will happen" (rosso con rosso, nero con nero).

**Ambito.** [AUTO]. Il test a casa non usa batteria.

**Come risolverlo.** Due strade, scegliete una:
- **A (più semplice, consigliata se Ambimat conferma J9):** adattatore EC5 → XT90 per la VESC; balance plug JST-XH (dal cavo del BOM) dalla batteria al J9 della powerboard. Nessuna saldatura.
- **B (strada ufficiale):** cavo a Y con spina 5,5×2,5 (J10), XT90 verso la VESC e EC5 verso la batteria, con filo da almeno 14–16 AWG e saldature con guaina termorestringente. Il filo del cavo a spirale (P03) **non** va bene qui.

In tutti e due i casi: SW1 su "battery" se la batteria entra da J9, su "jack" se entra da J10. Le foto del manuale non permettono di dirlo con certezza: verificate con il multimetro su J7 (19 V) prima di collegare il Jetson.

**Da comprare.**
- Adattatore **EC5 → XT90** (verificate prima il genere dei connettori sulla batteria e sulla VESC), oppure i componenti del cavo a Y (EC5, XT90, filo 14–16 AWG, guaina).

**Da recuperare in lab.** Il cavo JST-XH 3S (BOM), saldatore e guaina se scegliete B.

---

## P05. Nessun fusibile

**Problema in generale, ma solo sull'auto.** Senza fusibile il rischio c'è ogni volta che la batteria è collegata. Sul banco non c'è batteria, quindi non vale.

**Differenza con RoboRacer.** La guida non parla di fusibili. Il BOM del PCB della powerboard (V02.04) non ne contiene: ci sono solo diodi TVS e Schottky (**verificato**). Il manuale dice solo di non superare 2 A sul ramo 12 V o 5 V.

**Perché è un problema.** Una batteria LiPo 3S da 6000 mAh 80C può erogare centinaia di ampere in un corto. Sulla linea batteria non c'è nessuna protezione. Un corto su un cavo o su un morsetto può incendiare la batteria o i cavi. La guida avverte già di un possibile incendio per polarità invertita.

**Ambito.** [AUTO].

**Come risolverlo.** Fusibile in linea sul positivo della batteria, subito dopo il connettore. Il valore va scelto da voi in base alla VESC (continuo 80 A, picco 120 A) e al motore: non lo stabilisco io. Provate sempre con la batteria dentro la borsa ignifuga.

**Da comprare.** Portafusibile in linea + fusibile (tipo e taglia da decidere).

**Da recuperare in lab.** Niente.

---

## P06. Allarme tensione LiPo e cut-off della VESC

**Problema in generale, ma solo sull'auto.** Ogni uso su batteria LiPo ha il rischio di scarica profonda. Non blocca il primo test: è una protezione consigliata.

**Differenza con RoboRacer.** Il manuale della powerboard prevede un **header a 9 pin (J8)** per saldare un controllo tensione LiPo con display. Non è nel BOM, né nella guida. La VESC 6 MkVI dichiara un ingresso **11,1–60 V** ([Trampa](https://trampaboards.com/vesc-6-mkv-in-cnc-t6-silicone-sealed-aluminium-box-with-genuine-xt90-connectors--vedder-electronic-speed-controller-trampa-special-p-27536.html)).

**Perché è un problema.**
- Una 3S piena è 12,6 V, nominale 11,1 V, scarica sotto i 9,6 V. Sotto 11,1 V la VESC è fuori dal range dichiarato: o si spegne presto, o va impostato il cut-off.
- Scaricare una LiPo sotto circa 3 V a cella la danneggia in modo permanente. Senza allarme, nessuno se ne accorge.

**Ambito.** [AUTO].

**Come risolverlo.** Configurate i limiti di tensione della batteria in VESC Tool. Comprate un allarme di tensione per LiPo 3S (buzzer).

**Da comprare.** Allarme tensione LiPo 3S (consigliato).

**Da recuperare in lab.** Niente.

---

## P07. Il caricabatterie non ha il cavo EC5

**Problema solo in un caso specifico.** Esiste solo se la scatola del caricabatterie in lab non contiene un cavo EC5. Se c'è, non è un problema.

**Differenza con RoboRacer.** La guida usa una "charge adapter" dalla batteria. Nel BOM la riga si chiama "LiPo Battery Charger (with EC5 Cable)". Il prodotto è un **HTRC C150** (AC/DC, 150 W, 10 A), la cui confezione include cavo AC, cavo DC, cavo di bilanciamento, borsa ignifuga e un adattatore multi-connettore **Deans / XT60 / EC3 / Tamiya / Tamiya Mini / JST / Futaba / TRX**. L'EC5 non è elencato.

**Perché è un problema.** Le batterie Zeee hanno EC5. Senza il cavo giusto non si ricaricano, o si improvvisa un collegamento. Quella che ho trovato è solo la descrizione, non il contenuto della scatola (**da verificare in lab**).

**Ambito.** [AUTO] (la ricarica serve solo con la batteria).

**Come risolverlo.** Aprite la scatola del caricabatterie in lab: se c'è un cavo EC5, il problema non esiste. Altrimenti un cavo di carica EC5 → XT60 o banane. Caricate a 0,5–1C, dentro la borsa ignifuga, e usate il cavo di bilanciamento.

**Da comprare.** Cavo di carica EC5 (solo se manca).

**Da recuperare in lab.** Caricatore con tutti i suoi cavi e la borsa ignifuga.

---

## P08. Uscita video: solo DisplayPort; il dummy plug non basta

**Problema in generale per la prima installazione.** Serve sempre uno schermo reale con DisplayPort e una tastiera per installare JetPack. Dopo l'installazione il problema sparisce: il dummy plug serve e si lavora via SSH. L'adattatore DP→HDMI si compra solo se in lab non c'è un monitor DP.

**Differenza con RoboRacer.** La guida non parla di monitor. Il BOM ha un "HDMI-to-HDMI cable (car to display)" e un "DP emulator". Il Jetson Orin Nano ha **solo** l'uscita DisplayPort: l'HDMI non esiste ([guida NVIDIA](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/hardware_layout.html)). La carrier Yahboom dichiara le stesse porte dell'NVIDIA (**da verificare** sulla scheda).

**Perché è un problema.**
- Il cavo HDMI-HDMI non si può collegare a niente, a meno che la scheda Yahboom abbia una presa HDMI.
- Il dummy plug UGREEN è un finto monitor (EDID): mantiene attiva la grafica quando il sistema è già installato e gira senza schermo. **Non mostra niente e non ha input.**
- L'installer di JetPack 7.2.1 è interattivo ([NVIDIA quick start](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/quick_start.html)): menu UEFI con Esc, conferma del firmware QSPI con Y entro 30 secondi, scelta del disco da cancellare in GRUB, procedura guidata del primo avvio. Senza schermo e tastiera si fa alla cieca e si rischia di cancellare il disco sbagliato.

**Ambito.** [TEST] per il primo setup. [AUTO] per il debug, e anche come dummy plug quando il Jetson va senza monitor.

**Come risolverlo.**
- Per l'installazione: monitor con DisplayPort + cavo DP, **oppure** monitor HDMI + adattatore o cavo DP→HDMI, più tastiera USB. Se un adattatore passivo non dà immagine, provate uno attivo.
- Dopo l'installazione: SSH, e dummy plug nel DP solo se servono applicazioni grafiche (VNC, RViz).

**Da comprare.** Adattatore DP→HDMI, solo se in lab non c'è un monitor con DP.

**Da recuperare in lab.** Monitor, tastiera e mouse USB.

---

## P09. Wi-Fi e antenne: le Superbat non sono adatte

**Problema solo in un caso specifico.** Le antenne Superbat non sono adatte in generale (probabile), ma il problema pratico esiste solo se le 2 antenne del kit Yahboom non si trovano in lab.

**Differenza con RoboRacer.** La guida avvita due antenne sul Jetson. Il BOM ha 2 antenne **Superbat RP-SMA 8 dBi con pigtail RG178 per schede mini-PCIe**. Il listing dice: "adatto solo per schede di rete Mini PCI-E, non per schede di rete M.2 NGFF". Il Jetson ha il Wi-Fi su **M.2 Key E**. Il kit Yahboom include "WiFi network card, two antennas" (**verificato**, [GitHub Yahboom](https://github.com/YahboomTechnology/Jetson-ORIN-NANO-SUPER)).

**Perché è un problema.**
- Le Superbat probabilmente non si collegano al modulo (connettore diverso, di solito MHF4 sulle schede M.2).
- L'unica porta Ethernet del Jetson va alla LiDAR (P01): senza antenne non avete rete per SSH, Foxglove o internet.

**Ambito.** [ENTRAMBI].

**Come risolverlo.** Usate le 2 antenne della scatola Yahboom. Se non ci sono, adattatore Wi-Fi USB (un'altra USB: il Jetson ha 4 porte USB-A, ne usate 3 con VESC, Gemini e dongle del pad).

**Da comprare.** Niente se le antenne Yahboom ci sono. Altrimenti pigtail MHF4 → RP-SMA (verificate il connettore sulla scheda Wi-Fi) o un dongle Wi-Fi USB.

**Da recuperare in lab.** Le 2 antenne del kit Yahboom (e la scatola).

---

## P10. Flash di JetPack 7.2.1 sul kit Yahboom

**Problema solo in un caso specifico.** Il flash da zero su NVMe vuoto è un passaggio da fare sempre, ma non è un problema. Diventa un problema solo se il firmware del Jetson è vecchio (UEFI/QSPI 36.0 o precedente): in quel caso serve un PC Ubuntu x86, perché la carrier non ha lo slot microSD. Il kit "Without SSD" non è un difetto in sé. La versione del firmware si controlla con Esc all'avvio.

**Differenza con RoboRacer.** La guida è per il Xavier NX e parla di software solo dopo l'hardware. Noi abbiamo deciso JetPack 7.2.1 (DEC-13 del TDD). Il kit Yahboom è venduto con una immagine Ubuntu 20.04 su un SSD da 256 GB; la nostra variante è "Without SSD" e **non ha slot microSD** (il testo Amazon dice "SUB motherboard does not have SD card slot").

**Perché è un problema.**
- La guida NVIDIA per JetPack 7.2 usa una **ISO su chiavetta USB** (16 GB o più, scritta con Balena Etcher da Windows, Mac o Linux; non si copia la ISO sulla chiavetta a mano). Le immagini microSD non sono più supportate da JetPack 7.2.
- C'è un controllo sul firmware: servono UEFI/QSPI **di generazione JetPack 6.x, versione sopra la 36.0**. Se il firmware è più vecchio, serve prima la procedura JetPack 6.x. Quella usa una microSD, che voi non avete, oppure SDK Manager su un **PC Ubuntu x86** (**verificato**, pagine NVIDIA; vale per il dev kit NVIDIA, per Yahboom **da verificare**).
- L'SSD NVMe da 500 GB è vuoto e va installato da zero: è un passaggio in più, non un difetto. La variante "Without SSD" va bene perché l'NVMe l'avete già.

**Ambito.** [ENTRAMBI] (si fa una volta sola, ma prima di tutto).

**Come risolverlo.** Fate il flash **prima delle vacanze**, con monitor e tastiera (P08). Passi: ISO su chiavetta, NVMe montato nello slot Key-M, boot dalla chiavetta (Esc), conferma firmware, installazione sull'NVMe. Poi immagine Docker `jet` (`docker compose build jet`), con internet.

**Da comprare.** Niente (la chiavetta probabilmente c'è).

**Da recuperare in lab.** Chiavetta USB ≥ 16 GB; se il firmware è vecchio, un PC Ubuntu x86 con SDK Manager e un cavo USB-C dati; un jumper per il recovery (pin 9-10 dell'header) solo in quel caso.

---

## P11. Il Jetson è un kit Yahboom, non NVIDIA

**Problema in parte generale, in parte solo in un caso specifico.** La documentazione del repo che non dice Yahboom è sbagliata in generale. Il PoE in uscita è un rischio solo se la carrier lo eroga davvero sulla porta verso la LiDAR, ed è **da verificare**.

**Differenza con RoboRacer.** La guida e tutta la documentazione del repo parlano di "NVIDIA Jetson Orin Nano Developer Kit". Voi avete il **kit Yahboom "SUB"** con carrier propria ("new official carrier board design", "supports POE power supply and POE power supply output", "one-button power on and off", testo Amazon).

**Perché è un problema.**
- Il PoE in uscita dalla porta Ethernet è pericoloso per la LiDAR: se la porta eroga corrente, potrebbe darla a un dispositivo non PoE (**da verificare**).
- Range di ingresso DC, jack, pin del recovery, numero di USB: **non scritti** nelle fonti che ho letto. Il sito Yahboom ha risposto 429 e la pagina GitHub non elenca le specifiche.
- README, TDD e BOM non dicono Yahboom.

**Ambito.** [ENTRAMBI].

**Come risolverlo.** Leggete la scheda tecnica Yahboom (cartella "01.Get started" del [loro GitHub](https://github.com/YahboomTechnology/Jetson-ORIN-NANO-SUPER) o la pagina prodotto) prima del test, soprattutto la parte PoE. Verificate di persona le etichette sulla carrier. Aggiornate la documentazione (P14).

**Da comprare.** Niente.

**Da recuperare in lab.** La scatola del kit Yahboom con tutti gli accessori e il manuale.

---

## P12. Cavi USB, camera e joystick

**Problema solo in casi specifici, di gravità bassa.** Il cavo della Gemini manca solo se non c'è nella scatola e non avete altro a casa. Il joystick pone un problema solo se su Linux gli assi non coincidono con `joy_shaper.yaml`.

**Differenza con RoboRacer.** La guida usa un hub USB per VESC e LiDAR (Hokuyo USB). Noi non abbiamo l'hub: il Jetson ha 4 USB-A (VESC, Gemini, dongle: bastano).

**Perché è un problema.**
- **Gemini 335L**: il [datasheet Orbbec](https://www.orbbec.com/products/stereo-vision-camera/gemini-335l/) elenca nella confezione un cavo "USB Type-C to Type-A data + power" (**verificato**) e raccomanda di usare quello. Cavi più lunghi (fino a 3 m) devono essere USB-IF certificati. Va su una porta USB 3.
- **Joystick 8BitDo Ultimate 2C**: dongle 2.4G e cavo USB sono nella confezione (**verificato**, 8BitDo), ma la compatibilità dichiarata è solo Windows e Android (**Linux non dichiarato**). La numerazione degli assi su Linux può non coincidere con `joy_shaper.yaml` (aperto come T-01).
- **VESC → Jetson**: i 3 cavi micro-USB del BOM (1 m, nylon) vanno bene se sono cavi dati; il tipo di porta USB della VESC non è scritto.

**Ambito.** [TEST] (camera e pad), [AUTO] (VESC).

**Come risolverlo.** Al banco: `ros2 topic echo /joy` con il pad e la tabella degli assi (`make joy JOY_ARGS=--show`). Usate il cavo incluso della Gemini. Come ripiego avete cavi A→C e adattatori a casa (usate cavi con dati e alimentazione, USB 3).

**Da comprare.** Niente.

**Da recuperare in lab.** Il cavo USB-C della Gemini se è rimasto nella scatola lì.

---

## P13. Piano di montaggio e supporti non nel BOM

**Problema in generale, ma solo sull'auto.** Senza platform deck e staffe l'auto non si monta, sempre. Non c'entra col test a casa.

**Differenza con RoboRacer.** La guida monta VESC, Jetson, powerboard e LiDAR su una **Platform Deck** tagliata al laser, con distanziali da 25 mm e viti M3/M5. Nel repo `hardware/cad/` è vuoto e il BOM non ha né la platform deck né le staffe per LiDAR e camera. La riga "6mm hex 25mm M3 standoffs" del BOM è **vuota** (nessuna quantità, prezzo o link).

**Perché è un problema.** Senza il piano, nessun pezzo ha dove stare sull'auto. La Rally VXL non è la Slash: il foro del telaio 7422 va verificato sul pezzo vero (nota nel TDD). Le staffe per SL450 (4 viti M3 da sotto) e Gemini non sono previste.

**Ambito.** [AUTO].

**Come risolverlo.** Scegliete se tagliare al laser o stampare in 3D la platform deck (la guida linka i file su Google Drive). Verificate se il kit da 140 distanziali (riga 11 del BOM) contiene anche i 25 mm.

**Da comprare.** Distanziali da 25 mm se mancano; materiale per la platform deck.

**Da recuperare in lab.** Kit viti M3/M5, distanziali, il telaio e la Traxxas.

---

## P14. Documentazione del repo da correggere

**Problema in generale, di gravità bassa.** La documentazione del repo è sbagliata o incompleta sempre, ma non blocca nessun test.

**Differenza con RoboRacer.** Non applicabile.

**Perché è un problema.** README e TDD chiamano il Jetson "NVIDIA Jetson Orin Nano Developer Kit". Il TDD ha T-11 aperto (batteria → XT90 non nel BOM) e T-07 (regola udev della VESC). Non c'è un runbook di cablaggio.

**Ambito.** [ENTRAMBI].

**Come risolverlo.** Aggiornare README e TDD (Yahboom, 19 V dal J7, risoluzione di T-11), collegare questo documento da `docs/software/docker.md`, "Car bringup".

**Da comprare.** Niente.

**Da recuperare in lab.** Niente.

---

# Elenco finale

## Obbligatorio comprare

- **Adattatore EC5 → XT90** (batteria → VESC) **oppure** i componenti del cavo a Y (EC5, XT90, filo 14–16 AWG, guaina termorestringente). [AUTO, P04] Controllate prima il genere dei connettori su batteria e VESC.
- **Fusibile in linea + portafusibile** sulla linea batteria. [AUTO, P05] Taglia da decidere voi.
- **Cavo di carica EC5** per il caricabatterie C150, **solo se in lab non ce n'è uno nella scatola.** [AUTO, P07]
- **Header pin per il servo:** già ordinati, non ancora arrivati. [AUTO, P13/BOM]

## Comprare solo se il lab non lo ha

- Adattatore DP→HDMI. [TEST, P08]
- Allarme tensione LiPo 3S. [AUTO, P06] Consigliato, non bloccante.
- Pigtail MHF4 → RP-SMA o dongle Wi-Fi USB, solo se le antenne Yahboom non ci sono. [P09]
- Distanziali da 25 mm, se il kit da 140 pezzi non li include. [AUTO, P13]
- Materiale per la platform deck (laser o stampa 3D). [AUTO, P13]

## Da prendere in lab, per il test a casa

- **2 antenne** del kit Yahboom e la scatola del kit con manuale e accessori.
- **Alimentatore 19 V** del kit Yahboom (se non l'avete già a casa).
- **Alimentatore da banco o adattatore 12 V / 1 A** con cavetti, per la LiDAR.
- Multimetro, cacciavite piccolo, spelafili.
- **Monitor** (DP oppure HDMI con adattatore), **tastiera e mouse USB**.
- **Chiavetta USB 16 GB o più.**
- Il cavo USB-C della Gemini, se è rimasto in lab.
- Opzionale, per provare anche la powerboard a casa: 1 powerboard e 1 cavo DC maschio-maschio 5,5×2,5.

## Da prendere in lab, per l'auto (non servono a casa)

- Powerboard, VESC, batterie Zeee (2), caricabatterie HTRC C150 con tutti i cavi, borsa ignifuga.
- Traxxas Rally, kit viti e distanziali, cavo PPM, cavi micro-USB, adattatori bullet 4 → 3,5 mm (3), cavo JST-XH 3S da 200 mm, cavi DC maschio-maschio.
- Saldatore e guaina, se scegliete il cavo a Y.

## Informazioni che mi mancano (rispondete o incollate)

1. Scheda tecnica Yahboom "SUB": range di ingresso DC, PoE in uscita sì/no, porte, recovery. Il sito Yahboom ha dato 429 (troppe richieste).
2. Che connettore ha la VESC lato batteria (XT90 maschio o femmina) e genere dei bullet delle fasi.
3. Che connettore ha la batteria (EC5 maschio o femmina).
4. Revisione stampata sul PCB della powerboard e quante schede avete ricevuto.
5. Contenuto della scatola del caricabatterie (c'è un cavo EC5?).
6. Cosa c'è in lab: monitor DP, alimentatori da banco, PC Linux x86.
7. Se Ambimat conferma la corrente massima di J9 (balance plug).
