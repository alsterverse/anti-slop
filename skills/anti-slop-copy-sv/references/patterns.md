# Mönster: granskningen

Läs det här när det första utkastet finns, och gå igenom utkastet en gång. Där ett mönster är uppmätt står det hur ofta det förekom i den svenska delen av korpusen (`tools/copy-corpus`): i Claudes 54 texter och i 45 texter som människor skrev före 2022 i samma genrer. (L) betyder att `copycheck_sv.py` kontrollerar det. En träff bevisar lite; en klunga är avslöjandet. När ett mönster är rätt för texten, behåll det och säg varför i överlämningen.

## 1. Chatten runt texten

Claude lämnar samtalet kvar i arbetet: 54 % av texterna hade minst ett av de här, och ingen mänsklig text hade det.

- **Ett svar överst** (L, FAIL): "Här är ett utkast:", "Här är ett förslag på LinkedIn-inlägg:", "Absolut! Här kommer". Claude 31 %, människor 0 %. Stryk det; texten börjar med sin egen första rad.
- **Ett erbjudande i slutet** (L, FAIL): "Vill du att jag skriver en kortare version?", "Säg till om du vill ha det mer formellt", "Skicka gärna siffrorna så gör jag en färdig version". Claude 35 %, människor 0 %. Stryk det; erbjudanden går i chatten.
- **Anteckningar om texten inuti den** (L, WARN): "Fyll i det som står inom hakparenteser", "Jag har gissat att mottagaren skriver under i appen", "Anm. Texten bygger bara på de uppgifter du gav". Claude 48 %, människor 0 %. Antaganden och frågor flyttas till överlämningen.
- **Ett anteckningsblock efter ett streck** ("Några saker att justera innan du publicerar", "Två saker att kolla innan du skickar"). Samma åtgärd.
- **En ämnesrad** där ingen bad om ett mejl. Behåll den när texten är ett mejl som personen ska skicka.
- **Flera versioner** när en efterfrågades. Skriv den ena; erbjud andra i chatten.

## 2. Luckor och påståenden

- **Hakparenteser där fakta ska stå** (L, WARN, var och en listad): `[Namn]`, `[antal]`, `[X kr]`, `[Namn på boendet]`. Claude 69 %, människor 0 %. Fråga efter faktumet innan du skriver. Går det inte att få fram, en lucka per faktum som saknas, var och en listad i överlämningen, och aldrig en lucka för något underlaget innehåller.
- **Ett påstående byggt runt en lucka**: "Bokningarna ökade med [X] %". Meningen är ett påstående som väntar på data: fråga efter siffran eller stryk påståendet.
- **Motsatt misstag**: en påhittad siffra, ett kundcitat ingen har sagt, "upp till 30 % snabbare". Värre än en lucka. Stryk det.
- **Påståenden ingen kan kontrollera** (L, WARN): `Över 10 000 nöjda kunder`, `betrodd av ledande företag`, `99,9 % upptid`, fem stjärnor, ett omdöme utan namn. Behåll bara det kunden har bekräftat, med källa, lugnt placerat; annars stryk det och fråga i överlämningen.

## 3. Form

- **"Etikett: förklaring"**: "Kund: Bergslagens Mejeri", "Utmaningen: ordrarna kom per telefon". Claude 43 %, människor 9 %. Skriv meningar; behåll etiketter i formulär, specifikationer, CV och metadata, där de hör hemma.
- **Fetstil i början av varje stycke eller punkt**: "**Hitta en tid.** Medlemmarna filtrerar på...". I 72 % av Claudes texter. Inte jämfört med människor, eftersom webbtext tappar sin formatering. Fetmarkera en term läsaren letar efter, eller ingenting.
- **Antal som annonseras**: "Tre saker vi lärde oss". Claude 15 %, människor 2 %. Ge sakerna; antalet tillför inget.
- **Rubriker och punktlistor i en kort text**: ett mejl på 200 ord med tre rubriker, skäl uppstyckade i punkter. Stycken bär ett resonemang; punkter bär saker.
- **En rad hashtaggar**: 4 % av Claudes texter, ingen mänsklig text. I ett inlägg en till tre riktiga taggar som publiken följer, i slutet.
- **Upprepning**: samma faktum i fyra avsnitt, ett avsnitts sista rad som upprepar rubriken. Säg det en gång.
- **En engelsk rad i en svensk text** (L, WARN): en anteckning eller en rubrik som blev kvar på engelska. Översätt den, eller stryk den om den var en anteckning till dig själv.

## 4. Kadens

- **Korta meningar** (L, tillsammans med kolon: rhythm WARN, i DOCX, Markdown och text på 150 ord eller mer): median 12 ord i Claudes texter mot 16 hos människor, kortare i åtta av nio genrer. Varningen slår till på 28 % av Claudes texter och ingen mänsklig. Foga ihop meningar som delar subjekt eller orsak.
- **Kolonet som avslöjar**: "Resultatet: färre samtal." Gör det till en mening: "Samtalen till receptionen halverades."
- **Staccato**: "Snabbt. Enkelt. Ditt." I copy är det en sloganmaskin; i en godnattsaga ("Tass. Tass. Tass.") kan det vara rätt.
- **Jämna stycken**: varje stycke tre meningar långt. Låt innehållet bestämma längden.

## 5. Hur läsaren ramas in

- **Lättnad som nytta**: "du slipper ringa", "så att du slipper leta", "utan att behöva". Claude 20 %, människor 2 %. En gång går bra; som mönster för varje fördel läses det som en mall. Säg vad läsaren får.
- **"Direkt"** om allt som går fort: Claude 31 %, människor 13 %. Säg hur fort, eller låt bli.
- **"Du" överallt**: 85 % av Claudes texter tilltalar läsaren, mot 42 % av människornas, och Claude gör det även i VD-ord. Ett företag som har gjort något säger "vi".
- **Du och ni i samma text**: Claude 15 %, människor 4 %, oftast för att en anteckning till beställaren ("du") står kvar i en text till ett företag ("ni"). Välj ett tilltal.

## 6. Översatt engelska och äldre modellers fraser

Svensk text från andra modeller finns inte i korpusen än. De här mönstren kommer från de engelska mätningarna och från engelska fraser i svensk översättning. Claudes egna svenska texter hade nästan inga, men text från andra verktyg, kollegor och kunder har dem.

- **"Inte bara X utan också Y"** (L, REFLEX): Claude 0 %, människor 4 % (två debattartiklar). Säg Y.
- **Skyltar före slutet** (L, REFLEX): "Sammanfattningsvis", "Avslutningsvis". Claude 4 % (två debattexter), människor 0 %; människor skrev "Kort sagt" och "Sammantaget", som lintern låter vara. Sluta på den sista riktiga poängen.
- **Uppblåst betydelse** (L, REFLEX): "spelar en avgörande roll", "i dagens snabbföränderliga värld", "understryker vikten av". 0 % hos båda. Säg vad det gör, med faktumet.
- **Hypeord och översatt engelska** (L, REFLEX): banbrytande, revolutionerande, sömlös, kraftfull, i världsklass, världsledande, marknadsledande, helhetslösning, toppmodern, AI-driven, ta till nästa nivå, lås upp din potential, vi har dig täckt, i slutet av dagen, spelväxlare. Claude 0 %, människor 13 %: mänsklig marknadsföring använder dem, så det här är en kontroll av hype och husstil, inte av maskintext. Säg vad produkten gör.
- **Försvenskade lånord** (L, WARN): `öppen källkod`, `tidsfrist`, `dagordning`, `säkerhetskopia` och elva till; listan med räkningarna finns i `tools/copy-corpus/config/loanwords-sv.json`. I Arbetsförmedlingens platsannonser från 2024 står `deadline` 7 211 gånger mot 312 för `tidsfrist` och `open source` 1 461 gånger mot 84 för `öppen källkod`; i SOU är det tvärtom, 3 788 `tidsfrist` mot 10 `deadline`. Claude väljer myndighetsformen i arbetslivets texter: i 48 korta texter där begreppet beskrevs utan att namnges skrev Claude en försvenskning i 4 (8 %), och ingen av människornas texter i korpusen har någon. Varningen gäller löptext; `säkerhetskopia` i ett gränssnitt är Windows och macOS ord. Branschens egen svenska står kvar: `driftsätta`, `regelefterlevnad` och `e-post` i en platsannons är vanligare än lånen.
- **Ord som låter som reklam men är vanlig svenska**: spännande, smidig, enkelt, framtidens. Människorna använde dem oftare än Claude, och lintern låter dem vara. "Spännande" om egna nyheter och "stolta över att meddela": säg nyheten.
- **Färdiga öppningar och ramar** (L delvis): "Oavsett om du är X eller Y", "Föreställ dig en värld där", "Säg adjö till", "en resa" som metafor, "navigera" och "landskapet" om allt abstrakt. Börja med ämnet.
- **Avvisningskadensen**: `Inget verktyg. En plattform.` Högst en gång per sida.

## 7. Gränssnittstext

Målen finns i [interface.md](interface.md); det här är missarna att leta efter.

- **En hälsning som rubrik** (L, REFLEX): `Välkommen tillbaka, Anna!`. Sidan, perioden eller objektet som rubrik.
- **En rubrik som passar vilken produkt som helst**: `Effektivisera ditt arbetsflöde med AI`. Vad den här produkten gör för vem, med dess egna substantiv.
- **Kategorirubriker**: `Funktioner`, `Varför oss`, `Så funkar det`, `Om oss`. Vad besökaren ser eller får.
- **Reflexknappar**: `Läs mer`, `Kom igång`, `Boka en demo`. Verbet för den verkliga handlingen, eller bara en handling.
- **Ordrika platshållare** (L, WARN): `Sök efter vad som helst...`. `Sök`.

## 8. Husstil, inte avslöjanden

**Utropstecken** (människor 31 %, Claude 7 %) och **tankstreck som skiljetecken** (människor 33 %, Claude 7 %) är vanligare i mänsklig text än i Claudes. De är stil. Lintern rapporterar båda som REFLEX, och emoji i en textfil också, eftersom standardhusstilen inte har något av dem; för en kund vars stil använder dem undantar du dem med det skälet. Ett tankstreck blir ett kommatecken eller en punkt, eller två meningar. Replikstrecket i början av en replik och strecket i ett intervall utan mellanslag är svensk typografi och rapporteras inte.

## 9. Kanslisvenska är inget maskintecken

Ord som `säkerställa`, `avgörande`, `bidra till` och `möjliggöra` fanns i 27 % av människornas texter och i ingen av Claudes, delvis för att det mänskliga urvalet lutar åt kommunala dokument. De avslöjar inte en maskin, men byt dem under klarspråk när ett enklare ord fungerar.

## 10. Överkorrigering

Det andra sättet att misslyckas är en text så försiktig att den inte säger något.

- Varje specifik detalj bortslipad, varje påstående garderat ("kan potentiellt bidra till att förbättra").
- Varje mening kort och säker; ingen åsikt, inget "vi", inget skämt där genren har ett.
- Ett lanseringsinlägg med samma energi som ett PM.

Åtgärda det med materialet: en siffra, ett namn, en scen, ett verb som gör något. Lugn ram, rika ögonblick.
