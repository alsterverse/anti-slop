---
name: anti-slop-copy-sv
description: "Alsters copy-skill för svensk text som människor ska läsa: mejl, inlägg, offerter, kundcase, VD-ord, rapporter, platsannonser, webb- och gränssnittstext. Även för att skriva om eller granska svensk text som låter AI-skriven. Inte för kod, commits, README eller chattsvar."
---

# Anti-slop copy, svenska

Den här skillen gäller svensk text. Den bygger på 54 svenska texter av Claude och 45 svenska texter som människor skrev före 2022, i nio genrer (`tools/copy-corpus` i det här repot).

- **Claude avslöjar sig på svenska genom ramen och rytmen, inte genom orden.** Chattsvaret eller anteckningar runt texten (i 54 % av texterna, aldrig hos människor), hakparenteser där fakta ska stå (69 % mot 0 %), "etikett: förklaring" (43 % mot 9 %), meningar på 12 ord där människor skriver 16, och "du" till läsaren i 85 % av texterna mot 42 %.
- **Hypeord och översatt engelska** (banbrytande, i världsklass, ta till nästa nivå) var vanligare hos människorna än hos Claude. De är husstil och tecken på text från andra verktyg, inte på Claude. Svensk text från andra modeller är inte uppmätt än.

Skillen skriver mot båda och håller texten levande. Botemedlet mot slop är det specifika, inte det bleka: en platt, försiktig text där varje kant är bortslipad är nästa avslöjande drag.

Skillen äger orden. Hur de ser ut och hur mycket plats de får är anti-slop-design-skillens sak. Engelsk text har en egen skill, anti-slop-copy.

## Principer

1. **Texten är leveransen, inte ett svar.** Den börjar med sin egen första rad och slutar med sin egen sista; frågor, alternativ, anteckningar och erbjudanden går i chatten. Därför att ett inklistrat svar runt texten är det vanligaste avslöjandet av alla.
2. **Fakta kommer från personen.** Därför att ett påhittat faktum är värre än en lucka, och en text full av luckor är en blankett, inte ett utkast.
3. **Avsändaren talar till just den här läsaren, med ämnets egna substantiv.** Därför att om en konkurrents namn passar in utan ändring säger texten ingenting.
4. **Meningarna bär.** Blanda långa och korta, och foga ihop meningar som hör ihop. Därför att genererad texts kadens är det läsaren känner innan hen kan sätta ord på det.
5. **Energin kommer från materialet och läsarens värld, sagt rakt.** En riktig siffra, en namngiven kund, en scen läsaren känner igen, ett verb som gör något. Därför att lånad energi (hype, uppställda kontraster, uppblåsta adjektiv) ber läsaren att ta betydelsen på tro, och tar du bort den utan att lägga till något specifikt blir texten tråkig.

## När du skriver

Varje mål går att kontrollera i den färdiga texten.

1. Första raden är nyheten, poängen eller den hälsning genren kräver. Den sista är den sista riktiga poängen eller nästa steg, med ägare och datum där det finns.
2. Varje faktum om avsändaren, kunden och deras resultat finns i underlaget. Det som är sant om ämnet i allmänhet och om läsarens egen situation får sägas, och det bär energin när fakta är tunna: den första brödskivan före kaffet, åkeriets samtal klockan tio på kvällen. Att förklara vad ett givet faktum betyder för läsaren är inte att hitta på: en orderingång som växer snabbare än kapaciteten betyder längre väntan för kunderna. Ett faktum som saknas blir en lucka, `[kort etikett]`, för ett faktum, aldrig för meningen som gör texten värd att läsa; högst en per stycke, och varje lucka listas i överlämningen. Prova genom att läsa texten som om luckorna vore tomma: den ska fortfarande säga något läsaren vill veta. Saknas själva nyheten, fråga och stanna.
3. Genomsnittlig meningslängd nära människors i genren: landningssidor runt 9 ord, platsannonser och sagor runt 15, VD-ord, inlägg, PM och kundcase 16 till 18, debattexter runt 18 och offerter runt 21. Klarspråk: aktiv form, läsarens situation först, korta stycken men inte hackiga meningar.
4. Kolon inleder listor och tider. En mening som behöver ett kolon för att landa sin poäng skrivs om till en mening. Punktlistor för parallella saker som läsaren skummar; skäl, berättelser och resonemang stannar i meningar. Fetstil för en term läsaren letar efter, rubriker bara där texten behöver navigering.
5. Du till en läsare, ni till ett företag eller en grupp, aldrig båda i samma text. Landningssidor, annonser, platsannonser och svar till kunder tilltalar läsaren. Ett VD-ord säger "vi" om arbetet, och PM, offerter och inlägg använder tilltal sparsamt.
6. Skriven svenska, inte engelska i svenska ord: säg vad som händer i stället för att översätta en fras (`lås upp din potential`, `i slutet av dagen`, `vi har dig täckt`). Lånord som läsaren själv säger står kvar: `open source`, `deadline`, `agenda`, `backup`. Att försvenska dem (`öppen källkod`, `tidsfrist`, `dagordning`) låter som en myndighet eller en maskin. Välj ordet läsarens bransch använder, och ibland är det svenska: `driftsätta` och `regelefterlevnad` är vanligare än lånen i platsannonser. Inga särskrivningar: `kundtjänst`, aldrig `kund tjänst`. Kanslisvenska som `säkerställa` och `möjliggöra` är inget AI-tecken (27 % av människornas texter, inga av Claudes), men byt mot ett enklare ord när det finns ett.
7. Skiljetecknen följer svensk stil: citattecken ”så här”, med samma tecken på båda sidor, och semikolon sällan (ingen av människornas affärstexter i korpusen hade något); en punkt gör oftast jobbet bättre. Husstilen avgör resten. Utan en husstil gäller skillens standard: inga tankstreck, utropstecken eller emoji. Replikstrecket i dialog är typografi och får stå.

## Lägen

- **Skriv:** ny text. Flödet nedan.
- **Redigera (unslop):** befintlig text som ska sluta låta genererad. Behåll varje faktum, namn, siffra, citat, datum, påstående och skribentens slutsats i sin styrka; citat står ordagrant. Ändra bara det som kontrollen och granskningen pekar ut, och redovisa de ändrade raderna.
- **Granska:** bara en rapport. Kör kontrollen och granskningen, lista fynden med citat, ändra ingenting.

**Snabbläge,** när personen säger snabbt, grovt eller quick: hoppa över granskaren i ny kontext; behåll grundkraven, kontrollen och din egen granskning.

## Flöde

1. **Underlag.** Vad texten ska göra, vem som läser den, vad den ska få läsaren att göra, och vilka fakta den får använda. Fråga en gång, i ett meddelande, efter det som saknas och inte går att gissa.
2. **Läs** [references/interface.md](references/interface.md) för orden på en sida, en skärm eller i en mejlmall, och [references/genres.md](references/genres.md) för ett VD-ord eller ett kundcase. Läs inte mönsterlistan än: en lista över saker att undvika lockar fram dem.
3. **Skriv** mot målen ovan.
4. **Kontrollera** med skillens linter: `python3 <skill dir>/scripts/copycheck_sv.py <fil>`, eller för text som inte ligger i en fil, `python3 <skill dir>/scripts/copycheck_sv.py - <<'EOF'` följt av texten och `EOF`. Den läser Markdown, ren text, DOCX, PPTX, XLSX, PDF och texten i HTML och komponenter. Åtgärda varje FAIL, åtgärda eller undanta varje REFLEX med ett skäl (`slop-ignore: <check> <skäl>` i en kommentar, eller en `<fil>.slopignore` bredvid en DOCX, PPTX, XLSX eller PDF), titta på varje WARN.
5. **Granskning.** Läs [references/patterns.md](references/patterns.md) nu och gå igenom utkastet en gång mot den. För en text som spelar roll (en offert, ett case, allt som publiceras) ger du en granskare i ny kontext texten, beställningen, underlaget och [references/review.md](references/review.md), och agerar på dess omdöme.
När skillen körs inuti ett annat flöde som redan har samlat underlaget och har en granskare, hoppa över steg 1 och ge den granskaren [references/review.md](references/review.md).

6. **Lämna över.** Bara texten, klar att klistra in eller sparad som filen. Vid sidan av den: luckorna att fylla och fakta att bekräfta, kontrollens resultat på en rad, och varje mönster du behöll med flit och varför.

## Grundkraven

Aldrig i något som skickas, i något läge och något medium.

1. Inga chattrester i texten: inget svar överst till den som beställde, inget erbjudande i slutet om att arbeta om den. Lintern rapporterar det som FAIL i dokument, presentationer, sidor och text.
2. Aldrig ett påhittat faktum om avsändaren, kunden eller deras resultat: ingen siffra, inget citat, namn, kund, resultat eller källa som underlaget inte innehåller. Exempeldata i en prototyp, markerad som exempel, är en designfråga och inget påstående. Lintern kan inte skilja en given siffra från en påhittad i text; granskningen prövar varje siffra mot underlaget.
3. Ingen öppen lucka och ingen anteckning om vad som ska fyllas i, i text som skickas. I ett utkast är de tillåtna och listas i överlämningen; lintern listar var och en som WARN, eftersom den inte kan veta om texten är färdig.

En tonmanual, kundens eller avsändarens egen i dess varumärkes-skill, är ett låst system: följ den före målen, aldrig före grundkraven. [references/examples.md](references/examples.md) har par före och efter från korpusen.

---

Byggd av Alster. Reglerna för gränssnittstext är bearbetade från unslop av Damir Sokolovsky (CC BY 4.0) och Hallmark (MIT), via anti-slop-copy; mönstren är uppmätta med metoden från slop-forensics (MIT). Se [CREDITS.md](CREDITS.md).
