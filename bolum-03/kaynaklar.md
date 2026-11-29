# Bölüm 3 · Kaynaklar ve alıntılar

Her sayfa 29 Kasım 2026'da çalışma ortamından açılıp okundu (curl + metin çıkarma; PDF'ler pdftotext ile). Alıntılar İngilizce aslıyla verilir. Senaryoya giren her bilgi aşağıdaki satırlardan birine dayanır; hesaplar ayrıca gösterilir.

## 1. ABD DOE: "DOE Fundamentals Handbook: Nuclear Physics and Reactor Theory, Volume 2 of 2" (DOE-HDBK-1019/2-93)
- Adres: https://www.energy.gov/documents/doe-hdbk-1019-93vol2
- Bölüm "Neutron Life Cycle":
  - "Any reactor of a finite size will have neutrons leak out of it. Generally, the larger the reactor, the lower the fraction of neutron leakage."
  - "The multiplication factor that takes leakage into account is the effective multiplication factor (keff), which is defined as the ratio of the neutrons produced by fission in one generation to the number of neutrons lost through absorption and leakage in the preceding generation."
  - "So, the value of keff for a self-sustaining chain reaction of fissions, where the neutron population is neither increasing nor decreasing, is one. The condition where the neutron chain reaction is self-sustaining and the neutron population is neither increasing nor decreasing is referred to as the critical condition and can be expressed by the simple equation keff = 1 ."
  - "If the neutron production is greater than the absorption and leakage, the reactor is called supercritical. In a supercritical reactor, keff is greater than one, and the neutron flux increases each generation. If, on the other hand, the neutron production is less than the absorption and leakage, the reactor is called subcritical. In a subcritical reactor, keff is less than one, and the flux decreases each generation."
  - "When the multiplication factor of a reactor is not equal to exactly one, the neutron flux will change and cause a change in the power level."
- Bölüm "Reactor Kinetics":
  - "The reliance of the chain reaction on delayed neutrons makes the rate of change of reactor power controllable."
  - "The positive reactivity insertion is followed immediately by a small immediate power increase called the prompt jump. ... After the prompt jump, the rate of change of power cannot increase any more rapidly than the built-in time delay the precursor half-lives allow. Therefore, the power rise is controllable, and the reactor can be operated safely."
  - "In this case, the production of prompt neutrons alone is enough to balance neutron losses and increase the neutron population. The condition where the reactor is critical on prompt neutrons, and the neutron population increases as rapidly as the prompt neutron generation lifetime allows is known as prompt critical." (eklenen artı reaktivite βeff'e eşit olduğunda)
  - "A reactor whose reactivity even approaches prompt critical is likely to suffer damage due to the rapid rise in power to a very high level."
  - "The unit of reactivity is the dollar ($), where one dollar of reactivity is equivalent to the effective delayed neutron fraction ¯ eff."
- Kullanıldığı yer: Sahne 2 (k tanımı, kritik / kritik altı / kritik üstü), Sahne 3 (büyük reaktörde kaçış oranı küçük), Sahne 5 (anlık sıçrama, anlık kritik, dolar).
- Hesap (Sahne 2, seçilen örnek değerler): 1.000 × 0,9 = 900; 900 × 0,9 = 810; 1.000 × 1,1 = 1.100; 1.100 × 1,1 = 1.210.

## 2. ABD DOE: "DOE Fundamentals Handbook: Nuclear Physics and Reactor Theory, Volume 1 of 2" (DOE-HDBK-1019/1-93)
- Adres: https://www.energy.gov/documents/doe-hdbk-1019-93vol1
- Bölüm "Prompt and Delayed Neutrons":
  - "The great majority (over 99%) of the neutrons produced in fission are released within about 10-13 seconds of the actual fission event. These are called prompt neutrons."
  - "The delayed neutrons are emitted immediately following the first beta decay of a fission fragment known as a delayed neutron precursor. An example of a delayed neutron precursor is bromine-87"
  - "The delayed neutron fractions () for the fissile nuclides of most interest are as follows: uranium-233 (0.0026), uranium-235 (0.0065), uranium-238 (0.0148), and plutonium-239 (0.0021)."
  - "Half-lives vary from fractions of a second to almost a minute." (Tablo 3: öncül grupları 0,23 s ile 55,7 s arası)
  - "The average time for decay of precursors from uranium-235 is 12.5 seconds."
  - "A neutron generation time in the range of 10-4 seconds to 10-5 seconds or faster could result in very rapid power excursions, and control would not be possible without the dependence upon delayed neutrons to slow down the rate of the reaction. The average generation time, and hence the rate that power can rise, is determined largely by the delayed neutron generation time."
  - Örnek: "Assume a prompt neutron generation time for a particular reactor of 5 x 10-5 seconds and a delayed neutron generation time of 12.5 seconds. If  is 0.0065, calculate the average generation time." · "by operating the reactor such that a 0.0065 fraction of neutrons are delayed, the generation life time is extended to 0.0813 seconds, providing time for adequate operator control."
  - "If only prompt neutrons existed, reactor control would not be possible due to the rapid power changes."
- Diğer: "Fission neutrons are produced at an average energy level of 2 MeV" · su için örnek: 2 MeV'den 0,025 eV'ye "19.2 collisions" · "Fission and fast neutron production following neutron absorption in a fissionable nucleus occurs in about 10-13 seconds."
- Kullanıldığı yer: Sahne 3 (2 MeV, 19 çarpışma), Sahne 5 (tüm gecikmeli nötron bilgileri).
- Hesaplar: 0,0065 = %0,65 = 10.000'de 65; ortalama kuşak süresi = (1 − 0,0065) × 5 × 10⁻⁵ + 0,0065 × 12,5 = 0,0000497 + 0,08125 ≈ 0,0813 s ≈ 0,08 s; 0,0813 ÷ 0,00005 ≈ 1.626 ≈ 1.600 kat; 5 × 10⁻⁵ s = 1/20.000 s (saniyenin yirmi binde biri); 10⁻¹³ s = saniyenin on trilyonda biri.

## 3. ABD NRC: Reactor Concepts Manual, bölüm 2 "The Fission Process and Heat Production"
- Adres: https://www.nrc.gov/reading-rm/basic-ref/students/for-educators/02.pdf
- "Every fission releases a tiny amount of heat. Trillions of fissions per second are necessary to produce the high temperature, high pressure steam for the production of electricity."
- "This point of equilibrium is known as “criticality.” ... That is, the amount of power, and therefore heat, being produced is constant with time."
- "Because all neutrons that are produced by the fission process do not end up causing subsequent fissions, enough neutrons must be produced to overcome the losses and to maintain the “critical” balance needed for a constant power level. The neutrons that are lost to the fission process either “leak out” of the fuel area (escape) or are absorbed by materials that do not fission. The materials that absorbed neutrons and do not fission are called “neutron poisons.”"
- "Some of the neutrons released by fission will “leak” out of the reactor core area to be absorbed by the dense concrete shielding around the reactor vessel."
- "Neutron Poisons: Control Rods, Soluble Boron, Fission Products, Uranium-238, Structural Components" · "Uranium-238 will sometimes fission after absorbing a fast neutron. When it does not, it acts as a neutron poison. These neutron poisons are uncontrollable by the operator." · "Reactor operators can manipulate the total amount of poisons in the reactor by adjusting the position of the control rods. Also, in a pressurized water reactor, the operator can adjust the amount of boron that is dissolved in the reactor coolant."
- "U-235 does have a high probability of absorbing a neutron. However, the probability increases even more if the neutron is moving slower." · su "acting as a reflector to bounce back any high energy neutrons that try to escape"
- "Control Rods: IN → Fewer Neutrons → Power Down; OUT → More Neutrons → Power Up" · "Rod insertion adds neutron poisons to the core area, which makes fewer neutrons available to cause fission. ... Pulling the control rods out of the core removes poisons from the core area allowing more neutrons to cause fissions and increasing reactor power and heat production."
- "If the reactor coolant temperature increases, the water becomes less dense. This means that the water becomes less effective at slowing the neutrons down and more will leak out of the core. Conversely, if the coolant temperature decreases, the water becomes a better moderator"
- "In a boiling water reactor, the conversion of water into steam produces a dramatic change in the density of the water from the bottom to the top of the core. ... neutron moderation is much better towards the bottom of the core. In a pressurized water reactor, the high pressure of the reactor coolant will prevent all but just a very minimum amount of steam bubbles from being formed."
- "The plant systems, both normal operating and emergency, must be designed to maintain the fuel temperature low enough to prevent fuel damage. For example, if conditions approach an operating limit, the reactor protection system will rapidly insert the control rods to shut down the fission chain ... This rapid insertion of rods into the core is called a reactor trip or scram."
- "A reactor “scram” (or “trip”) is the rapid (two to four seconds) insertion of the control rods into the core to stop the fission chain reaction. Even though all of the fissioning in the core is not stopped, the chain reaction is broken down, which causes a significant decrease in reactor power in just a few seconds."
- "In a boiling water reactor, the control rods are inserted from the bottom of the reactor vessel into the core. In a pressurized water reactor, the control rods are inserted (dropped) from the top of the reactor vessel into the core."
- Bozunma ısısı: "we have systems designed to remove this heat after the plant is shut down (residual heat removal system, for example)."
- Kullanıldığı yer: Sahne 1, 3, 4, 6.

## 4. ABD NRC: Reactor Concepts Manual, bölüm 4 "Pressurized Water Reactor Systems"
- Adres: https://www.nrc.gov/reading-rm/basic-ref/students/for-educators/04.pdf
- Reaktör kabı şemasındaki etiketler: "CONTROL ROD DRIVE MECHANISM", "ROD TRAVEL HOUSING", "CLOSURE HEAD ASSEMBLY", "CONTROL ROD GUIDE TUBE", "CONTROL ROD DRIVE SHAFT", "CONTROL ROD CLUSTER (WITHDRAWN)", "UPPER CORE PLATE", "CORE BARREL", "LOWER CORE PLATE".
- Kimyasal ve hacim kontrol sistemi: "Add and remove boron as necessary"
- "Each of these plants has 193 fuel assemblies arranged inside a reactor vessel that has an internal diameter of 173 inches" (3D model oranı)
- Kullanıldığı yer: Sahne 4 (kapak üstünde sürücü mekanizmaları, mil, kılavuz tüp, küme; bor ayarı) ve 3D modeller.

## 5. ABD NRC: Reactor Concepts Manual, bölüm 1 "Nuclear Power for Electrical Generation"
- Adres: https://www.nrc.gov/reading-rm/basic-ref/students/for-educators/01.pdf (Bölüm 2'de okunan sayfa; alıntılar bolum-02/kaynaklar.md)
- "For pressurized water reactor fuel, there will also be guide tubes in which the control rods travel." · "Once the fuel has been enriched, it is fabricated into ceramic pellets."
- Kullanıldığı yer: Sahne 4 (kılavuz tüpler), Sahne 7 (seramik peletler).

## 6. ABD NRC sözlüğü (Glossary, tam metin)
- Adres: https://www.nrc.gov/reading-rm/basic-ref/glossary/full-text.html
- "Criticality: ... During normal reactor operations, nuclear fuel sustains a fission chain reaction or criticality. A reactor achieves criticality (and is said to be critical) when each fission event releases a sufficient number of neutrons to sustain an ongoing series of reactions."
- "Control rod: A rod, plate, or tube containing a material such as hafnium, boron, etc., used to control the power of a nuclear reactor. By absorbing neutrons, a control rod prevents the neutrons from causing further fissions."
- "Reactivity: A term expressing the departure of a reactor system from criticality. A positive reactivity addition indicates a move toward supercriticality (power increase). A negative reactivity addition indicates a move toward subcriticality (power decrease)."
- "Supercriticality: The condition for increasing the level of operation of a reactor. The rate of fission neutron production exceeds all neutron losses, and the overall neutron population increases."
- "Moderator temperature coefficient of reactivity: As the moderator (water) increases in temperature, it becomes less dense and slows down fewer neutrons, which results in a negative change of reactivity. This negative temperature coefficient acts to stabilize atomic power reactor operations."
- "Scram: The sudden shutting down of a nuclear reactor, usually by rapid insertion of control rods, either automatically or manually by the reactor operator. Also known as a "reactor trip"."
- "Chain reaction: ... A fission chain reaction is self-sustaining when the number of neutrons released in a given time equals or exceeds the number of neutrons lost by absorption in nonfissionable material or by escape from the system."
- Kullanıldığı yer: Sahne 2, 4, 6.

## 7. ABD DOE: "NUCLEAR 101: How Does a Nuclear Reactor Work?"
- Adres: https://www.energy.gov/ne/articles/nuclear-101-how-does-nuclear-reactor-work
- "Inside the reactor vessel, the fuel rods are immersed in water which acts as both a coolant and moderator." · "Control rods can then be inserted into the reactor core to reduce the reaction rate or withdrawn to increase it."
- Kullanıldığı yer: genel çerçeve (Sahne 3-4) ve 3D modeller.

## Açılamayan / kullanılmayan
- Yok. (DOE el kitabı cilt 1 ilk denemede 502 verdi, ikinci denemede açıldı.)
- Benzetmeler (sabit hızdaki araç, gaz pedalı, yokuş) plan belgesinin ana benzetmesinden türetilir; fiziksel iddia taşımaz.
