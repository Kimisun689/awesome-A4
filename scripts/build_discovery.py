"""Build shareable, crawlable GitHub Pages routes from verified catalog entries."""
from datetime import datetime, timezone
import json
import re
import shutil
from html import escape
from html.parser import HTMLParser
from page_tools import page_tools
from contributor_credits import load_public_credits
from contributor_recognition import WORDS as RECOGNITION
from build_contribute import write_ranking
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

ORIGIN = "https://linghui.github.io/awesome-A4/"
REPO = "https://github.com/Linghui/awesome-A4/"
ORG_ID = ORIGIN + "#organization"
SITE_ID = ORIGIN + "#website"
LICENSES = {"CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
            "Public Domain / CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/"}
HREFLANG = {"pt": "pt-BR"}
# The existing high-stakes health handout remains in the gallery. Do not promote it
# via landing pages until its multilingual health instructions have been reviewed.
HOLD = {"clean-water-and-hygiene-guide"}
WORDS = {
    "en": ["Work details","Plain catalogue","Share","Link copied","Copy this link","Print settings","Source","Licence","Free A4 printables","Browse the gallery","Universal PDF","PDF preview","Portrait","Landscape","Single-sided","Double-sided"],
    "zh": ["作品详情","简明目录","分享","链接已复制","复制此链接","打印设置","原始文件","许可协议","免费 A4 打印作品","浏览画廊","通用 PDF","PDF 预览","竖版","横版","单面","双面"],
    "fr": ["Voir la fiche","Catalogue simple","Partager","Lien copié","Copier ce lien","Réglages d’impression","Source","Licence","Documents A4 gratuits à imprimer","Voir la galerie","PDF universel","Aperçu du PDF","Portrait","Paysage","Recto","Recto verso"],
    "es": ["Ver ficha","Catálogo sencillo","Compartir","Enlace copiado","Copia este enlace","Ajustes de impresión","Fuente","Licencia","Imprimibles A4 gratuitos","Ver la galería","PDF universal","Vista previa del PDF","Vertical","Horizontal","Una cara","Doble cara"],
    "sw": ["Maelezo ya kazi","Orodha rahisi","Shiriki","Kiungo kimenakiliwa","Nakili kiungo hiki","Mipangilio ya kuchapisha","Chanzo","Leseni","Vifaa vya bure vya kuchapisha vya A4","Tazama maktaba","PDF ya matumizi kwa wote","Muhtasari wa PDF","Wima","Mlalo","Upande mmoja","Pande mbili"],
    "pt": ["Ver detalhes","Catálogo simples","Compartilhar","Link copiado","Copie este link","Configurações de impressão","Fonte","Licença","Materiais A4 gratuitos para imprimir","Ver a galeria","PDF universal","Prévia do PDF","Retrato","Paisagem","Um lado","Frente e verso"],
    "ar": ["تفاصيل العمل","الفهرس المبسّط","مشاركة","تم نسخ الرابط","انسخ هذا الرابط","إعدادات الطباعة","المصدر","الترخيص","مواد مجانية للطباعة بحجم A4","تصفّح المعرض","ملف PDF عام","معاينة ملف PDF","عمودي","أفقي","وجه واحد","الوجهان"],
}
# Localized descriptions of the actual published sheet previews, limited to
# visually verified work/locale pairs. Other previews retain their existing alt.
PREVIEW_ALT = {
    ("family-paper-symbol-bingo", "en"): "A 3 × 3 grid of circles, triangles and squares, with nine clues below the board on the same sheet.",
    ("family-paper-symbol-bingo", "zh"): "由圆形、三角形和正方形组成的九宫格，同一张纸的棋盘下方列有九条线索。",
    ("one-story-four-windows", "en"): "Four picture boxes for a real event: beginning, change, someone's action and ending.",
    ("one-story-four-windows", "zh"): "四个空白画框，分别画出真实事件的开头、变化、人物的行动和结尾。",
}
READING_CIRCLE_LABEL = {
    "en": "Print a reading circle",
    "zh": "儿童共读：从一张纸开始",
    "fr": "Imprimer une activité de lecture en groupe",
    "es": "Imprimir una actividad de lectura en grupo",
    "sw": "Chapisha shughuli ya kusoma pamoja",
    "pt": "Imprima uma atividade de leitura em grupo",
    "ar": "اطبع نشاطًا للقراءة الجماعية",
}
# Descriptive titles and practical guidance for an existing six-page CC0 card set.
# Derived from the checked-in seven published PDF editions; not new printables.
BEDTIME_GUIDE = {'en': ('48 Printable Bedtime Conversation Cards (Free A4 PDF)',
        '48 family conversation prompts on six single-sided black-and-white A4 sheets, eight cards per sheet. Print '
        'only the theme you want; no cutting is necessary.',
        'How to use Pick a Card Tonight',
        ['Let the child pick a question. The adult answers first, then the child can answer, point or pass. Listen '
         'without judging or scoring.',
         'If a topic is difficult, ask whether the child wants you to listen or think it through together.',
         'For groups, choose light questions; skip names and private details, and do not record answers. Anyone can '
         'pass.']),
 'zh': ('亲子睡前聊天卡｜48张免费A4可打印提问卡',
        '48张家庭聊天卡，分为6组，每组8张、1页A4。黑白单面，只打印想玩的那一组，不剪也能指着玩。',
        '《今晚聊一张》怎么玩',
        ['孩子选一个问题，大人先答，再换孩子。孩子可以说、可以指，也可以跳过。先听完，不评价、不打分。',
         '如果聊到烦心事，先问孩子是希望你听，还是一起想办法。',
         '多人活动只选轻松题，不说姓名或私事，不记录答案。谁都可以跳过。']),
 'fr': ('48 cartes de conversation du soir en famille à imprimer gratuitement',
        '48 questions en six thèmes de huit cartes, sur six feuilles A4 en noir et blanc, à imprimer au recto '
        'seulement. Imprimez seulement le thème choisi ; découper est facultatif.',
        'Comment utiliser « Une carte pour ce soir »',
        ['L’enfant choisit une question. L’adulte répond d’abord ; l’enfant peut ensuite répondre, montrer ou passer. '
         'Écoutez sans juger ni attribuer de points.',
         'Si un sujet est difficile, demandez à l’enfant s’il souhaite être écouté ou réfléchir avec vous.',
         'En groupe, choisissez des questions légères, sans noms ni détails privés ; ne consignez ni n’enregistrez les '
         'réponses. Tout le monde peut passer.']),
 'es': ('48 tarjetas de conversación familiar antes de dormir para imprimir gratis',
        '48 preguntas en seis grupos de ocho tarjetas, en seis hojas A4 en blanco y negro, por una sola cara. Imprime '
        'solo el grupo que quieras; no hace falta recortar.',
        'Cómo usar «Elige una tarjeta esta noche»',
        ['El niño elige una pregunta. El adulto responde primero; después, el niño puede responder, señalar o pasar. '
         'Escuchen sin juzgar ni puntuar.',
         'Si algo le preocupa, pregunta si prefiere que lo escuches o que piensen juntos.',
         'En grupo, elijan preguntas ligeras, omitan nombres y datos privados y no anoten ni graben las respuestas. '
         'Cualquiera puede pasar.']),
 'pt': ('48 cartas de conversa em família antes de dormir para imprimir grátis',
        '48 perguntas em seis grupos de oito cartas, em seis folhas A4, em preto e branco, em uma só face. Imprima '
        'apenas o grupo desejado; não é preciso recortar.',
        'Como usar «Uma carta para esta noite»',
        ['A criança escolhe uma pergunta. O adulto responde primeiro; depois, a criança pode responder, apontar ou '
         'passar. Escutem sem julgar nem dar notas.',
         'Se algo incomodar, pergunte se ela quer que você escute ou que vocês pensem juntos.',
         'Em grupo, usem perguntas leves, sem nomes nem detalhes pessoais; não anotem nem gravem as respostas. '
         'Qualquer pessoa pode passar.']),
 'sw': ('Kadi 48 za mazungumzo ya familia kabla ya kulala za kuchapisha bure',
        'Maswali 48 katika makundi sita ya kadi nane, kwenye kurasa sita za A4, kwa rangi nyeusi na nyeupe, upande '
        'mmoja. Chapisha kundi unalotaka tu; si lazima kukata.',
        'Jinsi ya kutumia «Chagua Kadi Moja Leo Usiku»',
        ['Mtoto anachagua swali. Mtu mzima anajibu kwanza; kisha mtoto anaweza kujibu, kuonyesha au kuruka kadi. '
         'Sikilizeni bila kuhukumu wala kutoa alama.',
         'Jambo likimsumbua mtoto, muulize kama anataka umsikilize au mfikirie pamoja.',
         'Katika kikundi, chagueni maswali mepesi, msitaje majina au mambo ya faragha, wala msiandike wala kurekodi '
         'majibu. Mtu yeyote anaweza kuruka kadi.']),
 'ar': ('٤٨ بطاقة حوار عائلية قبل النوم للطباعة مجانًا',
        '٤٨ سؤالًا في ست مجموعات من ثماني بطاقات، على ست ورقات A4 بالأبيض والأسود وعلى وجه واحد. اطبع المجموعة التي '
        'تريدها فقط؛ لا حاجة إلى القص.',
        'كيفية استخدام «اختر بطاقة هذا المساء»',
        ['يختار الطفل سؤالًا ويجيب الكبير أولًا، ثم يمكن للطفل أن يجيب أو يشير أو يتجاوز. استمعوا من دون أحكام أو '
         'درجات.',
         'إذا كان الموضوع صعبًا، فاسأل الطفل إن كان يريد أن تستمع إليه أم أن تفكرا معًا.',
         'في المجموعة اختاروا أسئلة خفيفة وتجنبوا الأسماء والتفاصيل الخاصة ولا تسجلوا الإجابات. يمكن لأي شخص '
         'التجاوز.'])}
# Search-facing guidance for an existing one-page CC0 reading worksheet.
EVIDENCE_GUIDE = {'en': ['Reading Comprehension: Find Text Evidence (Free A4 Worksheet)',
        'A short story with four questions and a fold-back answer key. On one printable A4 sheet, practise '
        'finding evidence, making a likely inference and knowing when information is missing.',
        'How to use The Bookmark by the Window',
        ['Print one A4 sheet at actual size, single-sided. Fold the answer strip behind the page before '
         'reading.',
         'Read the story, say or write each answer and point to the clue. Decide whether the answer is '
         'stated, a likely inference or cannot be known.',
         'Unfold the key and discuss the evidence. Two answers are stated in the story, one is likely and '
         'one cannot be known. Answer aloud to reuse the sheet; pencil is optional.']],
 'zh': ['阅读理解练习：从短故事找证据｜免费A4练习纸',
        '一篇短故事、四道问题和可折到背面的参考答案。一张A4纸练习寻找原文证据、合理推断和识别信息不足。',
        '《窗边的书签》怎么玩',
        ['用原尺寸单面打印一张A4纸。读故事前把参考答案折到背面。',
         '阅读故事，口头或书面回答每一题，再指出线索。判断答案是原文所述、合理推测还是无法确定。',
         '展开答案，讨论证据：两题原文有明确答案，一题是合理推测，一题信息不足。口头回答可以复用纸张，铅笔可选。']],
 'fr': ['Compréhension de lecture : trouver des preuves dans le texte – fiche A4 gratuite',
        'Une histoire courte, quatre questions et un corrigé à replier. Sur une feuille A4, repérez les '
        'indices, faites une déduction probable et reconnaissez les informations manquantes.',
        'Comment utiliser « Le marque-page près de la fenêtre »',
        ['Imprimez une feuille A4 à taille réelle, au recto. Repliez la bande de réponses vers l’arrière '
         'avant la lecture.',
         'Lisez l’histoire, dites ou écrivez chaque réponse et montrez l’indice. Est-elle donnée par le '
         'texte, probable d’après les indices ou impossible à connaître ?',
         'Dépliez le corrigé et discutez des indices. Deux réponses sont données par le texte, une est '
         'probable et une est impossible à connaître. Répondez oralement pour réutiliser la feuille ; crayon '
         'facultatif.']],
 'es': ['Comprensión lectora: encontrar pistas en un texto – ficha A4 gratis',
        'Un cuento breve, cuatro preguntas y soluciones en una tira plegable. En una hoja A4, practica '
        'encontrar evidencias, hacer una deducción probable y reconocer cuándo faltan datos.',
        'Cómo usar «El marcapáginas junto a la ventana»',
        ['Imprime una hoja A4 a tamaño real por una sola cara. Dobla la tira de soluciones hacia atrás antes '
         'de leer.',
         'Lee el cuento, di o escribe cada respuesta y señala la pista. Decide si el cuento lo dice, si es '
         'una deducción probable o si no se puede saber.',
         'Desdobla las soluciones y comenta las pistas. El cuento da dos respuestas, una es probable y otra '
         'no se puede saber. Responde oralmente para reutilizar la hoja; el lápiz es opcional.']],
 'sw': ['Ufahamu wa kusoma: tafuta ushahidi katika hadithi – karatasi ya A4 bila malipo',
        'Hadithi fupi, maswali manne na ukanda wa majibu wa kukunja. Tumia ukurasa mmoja wa A4 kutafuta '
        'vidokezo, kufanya makisio yanayoungwa mkono na vidokezo na kutambua taarifa zinazokosekana.',
        'Jinsi ya kutumia «Alama ya kitabu karibu na dirisha»',
        ['Chapisha ukurasa mmoja wa A4 kwa ukubwa halisi, upande mmoja. Kunja ukanda wa majibu nyuma kabla '
         'ya kusoma.',
         'Soma hadithi, sema au andika kila jibu kisha onyesha kidokezo. Je, jibu limesemwa, linaelekea kuwa '
         'sahihi kutokana na vidokezo, au hatuwezi kulijua?',
         'Fungua ukanda wa majibu na jadilini vidokezo. Majibu mawili yameelezwa moja kwa moja katika '
         'hadithi, moja linaelekea kuwa sahihi na moja halijulikani. Jibu kwa mdomo ili utumie karatasi '
         'tena; penseli si lazima.']],
 'pt': ['Compreensão de leitura: encontrar evidências no texto – atividade A4 grátis',
        'Uma história curta, quatro perguntas e respostas numa faixa dobrável. Em uma folha A4, pratique '
        'localizar pistas, fazer uma inferência provável e reconhecer quando faltam informações.',
        'Como usar «O marcador de página junto à janela»',
        ['Imprima uma folha A4 em tamanho real, de um só lado. Dobre a faixa de respostas para trás antes da '
         'leitura.',
         'Leia a história, diga ou escreva cada resposta e aponte a pista. A história diz isso, é uma '
         'conclusão provável ou não dá para saber?',
         'Desdobre as respostas e converse sobre as pistas. Duas respostas estão na história, uma é provável '
         'e outra não dá para saber. Responda oralmente para reutilizar a folha; lápis opcional.']],
 'ar': ['ورقة عمل مجانية لفهم المقروء: استخراج الدليل من النص',
        'قصة قصيرة وأربعة أسئلة وشريط إجابات قابل للطي. تدرّب باستخدام ورقة A4 واحدة على إيجاد القرائن '
        'واستخلاص استنتاج مرجح ومعرفة متى لا تكفي المعلومات.',
        'كيفية استخدام «علامة الكتاب بجانب النافذة»',
        ['اطبع ورقة A4 واحدة بالحجم الفعلي وعلى وجه واحد. اطو شريط الإجابات إلى الخلف قبل قراءة القصة.',
         'اقرأ القصة وقل أو اكتب كل إجابة، ثم أشر إلى القرينة. هل الإجابة مذكورة في النص، أم هي استنتاج '
         'مرجح، أم لا يمكن معرفتها؟',
         'افتح شريط الإجابات وناقش القرائن. إجابتان مذكورتان في النص، وواحدة مرجحة، وواحدة لا يمكن معرفتها. '
         'يمكن الإجابة شفهيًا لإعادة استخدام الورقة؛ قلم الرصاص اختياري.']]}
# Reviewed page guidance for the existing seven one-page story picture editions.
STORY_PICTURE_GUIDE = {'en': ['Four-Box Picture Story Retelling Activity (Free A4 PDF)',
        'Draw a real everyday event in four boxes, without writing words. Then let a partner tell the story from '
        'the pictures. One printable A4 sheet, a pencil and a partner.',
        'How to use the four story boxes',
        ['Choose a small, everyday event, such as a walk or a game. Draw how it began, what changed, what someone '
         'did and how it ended. Use drawings, not written words.',
         'Let a partner tell the story from the pictures. Compare the two versions and notice whether the pictures '
         'made the order of events clear.',
         'In a family or small reading group, choose a harmless event. No one needs to share private information '
         'or a difficult experience. Anyone may pass.']],
 'zh': ['四格图画故事复述练习｜免费 A4 打印',
        '把一件真实的日常小事画在四个格子里，不写字，再请同伴看图讲故事。只需一张 A4 纸、一支笔和一位同伴。',
        '四格故事怎么玩',
        ['选一件日常小事，比如一次散步或一场游戏。画出开头、变化、人物的行动和结尾，只画图，不写字。',
         '请同伴看图讲故事，再比较两种讲法，看看画面是否清楚地表达了事情的先后顺序。',
         '家庭或小组共读时选择轻松的小事，不需要分享隐私或难过的经历，任何人都可以跳过。']],
 'fr': ['Raconter une histoire en quatre dessins – fiche A4 gratuite',
        'Dessine un petit événement réel du quotidien en quatre cases, sans mots. Puis demande à quelqu’un de '
        'raconter l’histoire à partir des dessins. Une feuille A4, un crayon et un partenaire suffisent.',
        'Comment utiliser les quatre cases',
        ['Choisis un petit événement du quotidien, comme une promenade ou un jeu. Dessine le début, ce qui a '
         'changé, ce que quelqu’un a fait et la fin, sans écrire de mots.',
         'Demande à ton partenaire de raconter l’histoire d’après tes dessins. Comparez vos versions et voyez si '
         'les images montrent clairement l’ordre des événements.',
         'En famille ou dans un petit groupe de lecture, choisis un événement sans difficulté particulière. Il '
         'n’est pas nécessaire de révéler des informations privées ou un souvenir pénible. Chacun peut passer son '
         'tour.']],
 'es': ['Contar una historia en cuatro dibujos – ficha A4 gratuita',
        'Dibuja un hecho cotidiano real en cuatro viñetas, sin escribir palabras. Luego pide a otra persona que '
        'cuente la historia a partir de los dibujos. Basta una hoja A4, un lápiz y un compañero.',
        'Cómo usar las cuatro viñetas',
        ['Elige un hecho cotidiano sencillo, como un paseo o un juego. Dibuja el inicio, lo que cambió, lo que '
         'alguien hizo y el final, sin escribir palabras.',
         'Pide a tu compañero que cuente la historia mirando los dibujos. Comparen sus versiones y observen si las '
         'imágenes muestran claramente el orden de los hechos.',
         'En familia o en un grupo pequeño de lectura, elijan un hecho sencillo. No hace falta compartir datos '
         'privados ni experiencias difíciles. Cualquiera puede pasar su turno.']],
 'sw': ['Kusimulia tukio kwa picha nne – karatasi ya A4 ya kuchapisha bure',
        'Chora tukio dogo la kweli katika visanduku vinne bila kuandika maneno. Kisha mwombe mwenzako asimulie '
        'hadithi kwa kutazama picha. Unahitaji karatasi moja ya A4, penseli na mwenzako.',
        'Jinsi ya kutumia visanduku vinne',
        ['Chagua tukio rahisi la kila siku, kama vile matembezi au mchezo. Chora mwanzo, kilichobadilika, '
         'alichofanya mtu na mwisho. Tumia picha tu, bila kuandika maneno.',
         'Mwombe mwenzako asimulie hadithi akitazama michoro. Linganisheni masimulizi yenu na angalieni kama picha '
         'zinaonyesha mpangilio wa matukio kwa uwazi.',
         'Katika familia au kikundi kidogo cha kusoma, chagueni tukio lisilo na mambo mazito. Hakuna anayelazimika '
         'kutoa taarifa za faragha au kueleza tukio la kuhuzunisha. Yeyote anaweza kuruka zamu.']],
 'pt': ['Reconte uma história em quatro desenhos – atividade A4 gratuita',
        'Desenhe um acontecimento real do dia a dia em quatro quadros, sem escrever palavras. Depois, peça a '
        'alguém para contar a história a partir dos desenhos. Basta uma folha A4, um lápis e uma pessoa para fazer '
        'dupla.',
        'Como usar os quatro quadros',
        ['Escolha um acontecimento simples, como um passeio ou uma brincadeira. Desenhe o início, o que mudou, o '
         'que alguém fez e o final. Não escreva palavras.',
         'Peça à outra pessoa para contar a história olhando os desenhos. Comparem as duas versões e vejam se as '
         'imagens deixam clara a ordem dos acontecimentos.',
         'Em família ou em um pequeno grupo de leitura, escolham acontecimentos leves. Ninguém precisa '
         'compartilhar informações privadas ou experiências difíceis. Qualquer pessoa pode passar a vez.']],
 'ar': ['نشاط إعادة سرد قصة بأربعة رسوم – ملف A4 مجاني للطباعة',
        'ارسم حدثًا يوميًا حقيقيًا في أربع خانات من دون كتابة كلمات، ثم اطلب من زميل أن يروي القصة من الرسوم. '
        'تحتاج إلى ورقة A4 واحدة وقلم رصاص وزميل.',
        'كيفية استخدام خانات القصة الأربع',
        ['اختر حدثًا يوميًا بسيطًا مثل نزهة أو لعبة. ارسم البداية وما تغيّر وما فعله أحد الأشخاص والنهاية. استخدم '
         'الرسوم من دون كلمات مكتوبة.',
         'اطلب من زميل أن يروي القصة بالنظر إلى الرسوم. قارنا الروايتين ولاحظا هل توضح الصور ترتيب الأحداث.',
         'في الأسرة أو مجموعة قراءة صغيرة، اختاروا حدثًا بسيطًا. لا يلزم مشاركة معلومات خاصة أو تجارب صعبة، ويمكن '
         'لأي شخص تجاوز دوره.']]}
# Existing printable kit quality-control exercise: verified against all seven print editions.
KIT_QA_GUIDE = {'en': ['Printable Kit Quality Check for Volunteers (Free A4 Worksheet)',
        'A reusable, one-page A4 training activity for spotting missing and duplicate sheets before distributing '
        'printed kits. Single-sided; no cutting needed.',
        'How to check a printed kit',
        ['In this exercise, a complete kit contains one guide, one game and one answer sheet. Look at the three '
         'symbols and identify which illustrated kit has a repeated sheet and which type is missing.',
         'Answer: Kit 2 repeats the game and is missing the answer sheet. Move one game sheet to the spare pile '
         'in the exercise and replace it with the spare answer sheet. Check all three kits again. You can point '
         'and explain rather than mark the sheet.',
         'At a real print station, keep one verified kit as a reference. Before handing out each kit, check each '
         'required sheet type, not only the total number of sheets.']],
 'zh': ['志愿者打印材料核对练习｜免费 A4 打印检查表',
        '一张可重复使用的 A4 练习纸，帮助发放前识别成套材料中的重复页和缺页。单面打印，无需剪裁。',
        '如何检查每一套打印材料',
        ['本练习中，完整的一套材料应有说明页、游戏页和答案页各一张。看三个符号，找出图中哪一套有重复页、缺了哪一种。',
         '参考答案：第2套重复了游戏页，缺少答案页。将其中一张游戏页放到备用区，补上备用答案页，再核对三套。只需指认和口述，不必在纸上做标记。',
         '在实际打印点，保留一套已核对无误的材料作为样本。发放前逐种核对所有应有的页，不只数总张数。']],
 'fr': ['Contrôle des lots imprimés pour les bénévoles – fiche A4 gratuite',
        'Une activité réutilisable sur une feuille A4 pour repérer les feuilles manquantes et les doublons avant '
        'distribution. Recto seulement, sans découpe.',
        'Comment vérifier chaque lot',
        ['Dans cet exercice, un lot complet contient un guide, un jeu et une feuille de réponses. Observez les '
         'trois symboles et trouvez le lot illustré qui contient un doublon. Quelle feuille manque ?',
         'Corrigé : le lot 2 contient deux feuilles de jeu et aucune feuille de réponses. Remettez une feuille de '
         'jeu en réserve et remplacez-la par la feuille de réponses disponible. Revérifiez les trois lots. Vous '
         'pouvez montrer les feuilles et expliquer sans écrire sur la fiche.',
         'Dans un point d’impression, gardez un lot vérifié comme modèle. Avant distribution, contrôlez chaque '
         'type de feuille requis, pas seulement leur nombre total.']],
 'es': ['Control de paquetes impresos para voluntarios – ficha A4 gratuita',
        'Una actividad reutilizable en una hoja A4 para detectar páginas repetidas o que faltan antes de repartir '
        'materiales. Por una sola cara, sin recortar.',
        'Cómo revisar cada paquete',
        ['En este ejercicio, un paquete completo contiene una guía, un juego y una hoja de respuestas. Observa '
         'los tres símbolos y señala qué paquete ilustrado tiene una hoja repetida. ¿Cuál falta?',
         'Solución: en el paquete 2 se repite el juego y falta la hoja de respuestas. Pasa una hoja del juego a '
         'la reserva y reemplázala por la hoja de respuestas de reserva. Vuelve a revisar los tres paquetes. '
         'Puedes señalar las hojas y explicarlo sin marcar el papel.',
         'En un punto de impresión real, guarda un paquete verificado como modelo. Antes de repartir, comprueba '
         'cada tipo de hoja necesario, no solo el total.']],
 'sw': ['Ukaguzi wa vifurushi vilivyochapishwa kwa wajitoleaji – karatasi ya A4 bila malipo',
        'Zoezi linaloweza kutumiwa tena kwenye karatasi moja ya A4, la kutambua karatasi zilizorudiwa au '
        'zinazokosekana kabla ya kugawa vifurushi. Upande mmoja, hakuna haja ya kukata.',
        'Jinsi ya kukagua kila kifurushi',
        ['Katika zoezi hili, kifurushi kamili kina mwongozo mmoja, mchezo mmoja na karatasi moja ya majibu. '
         'Angalieni alama tatu na onyesheni kifurushi kilicho na karatasi iliyorudiwa. Ni aina gani '
         'inayokosekana?',
         'Jibu: kifurushi cha 2 kina karatasi mbili za mchezo na hakina karatasi ya majibu. Wekeni karatasi moja '
         'ya mchezo kwenye akiba na badilisheni na karatasi ya majibu ya akiba. Kagueni vifurushi vyote vitatu '
         'tena. Mnaweza kuonyesha na kueleza bila kuweka alama kwenye karatasi.',
         'Katika sehemu ya kuchapisha, wekeni kifurushi kimoja kilichokaguliwa kama mfano. Kabla ya kugawa, '
         'kagueni kila aina ya karatasi inayohitajika, si jumla ya karatasi tu.']],
 'pt': ['Conferência de kits impressos para voluntários – atividade A4 gratuita',
        'Uma atividade reutilizável em uma folha A4 para identificar páginas repetidas ou faltantes antes da '
        'distribuição. Impressão de um só lado, sem recortar.',
        'Como conferir cada kit',
        ['Neste exercício, um kit completo contém um guia, um jogo e uma folha de respostas. Observe os três '
         'símbolos e aponte o kit ilustrado que tem uma folha repetida. Qual tipo está faltando?',
         'Resposta: o kit 2 tem duas folhas de jogo e nenhuma folha de respostas. Coloque uma folha de jogo na '
         'reserva e substitua-a pela folha de respostas da reserva. Confira novamente os três kits. Você pode '
         'apontar e explicar sem marcar o papel.',
         'Em um ponto de impressão real, mantenha um kit conferido como modelo. Antes de distribuir, confira cada '
         'tipo de folha necessário, não apenas o total.']],
 'ar': ['فحص الحزم المطبوعة للمتطوعين — ورقة عمل A4 مجانية',
        'نشاط قابل لإعادة الاستخدام على ورقة A4 واحدة لاكتشاف الأوراق المكررة والناقصة قبل توزيع الحزم. الطباعة '
        'على وجه واحد، ولا حاجة إلى القص.',
        'كيفية فحص كل حزمة',
        ['في هذا التمرين، تحتوي الحزمة الكاملة على دليل واحد ولعبة واحدة وورقة إجابات واحدة. لاحظ الرموز الثلاثة '
         'وحدد الحزمة المرسومة التي تحتوي على ورقة مكررة. ما نوع الورقة الناقصة؟',
         'الإجابة: تتكرر ورقة اللعبة في الحزمة 2، وتنقصها ورقة الإجابات. أعد ورقة لعبة واحدة إلى الاحتياط '
         'واستبدلها بورقة الإجابات الاحتياطية. أعد فحص الحزم الثلاث. يمكنك الإشارة إلى الأوراق والشرح دون وضع '
         'علامات على الورقة.',
         'في مكان الطباعة الفعلي، احتفظ بحزمة جرى التحقق منها لتكون نموذجًا. قبل التوزيع، افحص كل نوع مطلوب من '
         'الأوراق، لا العدد الإجمالي وحده.']]}

# Existing Shisima paper game: verified seven-language rules from the actual print editions.
SHISIMA_GUIDE = {'en': ['Shisima: Kenyan Two-Player Board Game (Free A4 PDF)',
        'Play a traditional game from the Tiriki community of western Kenya using a one-page printable A4 '
        'board and six paper pieces. Be first to make a straight line through the center.',
        'How to play Shisima',
        ['Cut out the six pieces or mark scraps of paper. Place three circles and three triangles on their '
         'matching dotted marks, leaving the center and the other two spots empty.',
         'Take turns sliding one of your own pieces along a line to an adjacent empty spot, around the rim '
         'or between the rim and the center. No jumping, capturing or sharing a spot.',
         'Win by aligning your three pieces through the center, with opposite endpoints. Three pieces around '
         'the rim do not count. Reset and alternate who starts. Optional house rule on this sheet: if each '
         'player has made 12 moves without a winner, call it a draw.']],
 'zh': ['Shisima 肯尼亚双人传统棋类游戏｜免费 A4 打印 PDF',
        '一张 A4 棋盘、六枚纸棋子，体验肯尼亚西部蒂里基传统双人游戏。率先让自己的三枚棋子连成穿过中心的直线即可获胜。',
        'Shisima 怎么玩',
        ['剪下六枚棋子，也可以在废纸片上画标记。将三个圆形棋子和三个三角形棋子分别放在对应的虚线标记上，中心和另外两个点留空。',
         '轮流沿线将自己的一枚棋子移动到相邻的空点，可以沿外圈移动，也可以进出中心。不跳跃、不吃子、不共用一个点。',
         '自己的三枚棋子连成穿过中心的直线、两端相对即获胜，外圈三个不算。复位后交换先手。本页可选家规：每人走满12次仍无人获胜，即为平局。']],
 'fr': ['Shisima : jeu de plateau kényan à deux – PDF A4 gratuit',
        'Un jeu traditionnel de la communauté tiriki de l’ouest du Kenya, avec un plateau A4 à imprimer et '
        'six pièces en papier. Alignez trois pièces par le centre pour gagner.',
        'Comment jouer au Shisima',
        ['Découpez les six pièces ou dessinez leurs symboles sur des bouts de papier. Placez trois ronds et '
         'trois triangles sur les marques en pointillés correspondantes. Laissez le centre et les deux '
         'autres points libres.',
         'À tour de rôle, faites glisser une de vos pièces le long d’une ligne vers un point libre voisin, '
         'sur le bord ou entre le bord et le centre. Pas de saut, de prise ni de point partagé.',
         'Gagnez en alignant vos trois pièces par le centre entre deux points opposés. Trois pièces sur le '
         'bord ne comptent pas. Remettez les pièces en place et changez de premier joueur. Règle facultative '
         'propre à cette fiche : après 12 déplacements par joueur sans gagnant, déclarez un match nul.']],
 'es': ['Shisima: juego de tablero keniano para dos – PDF A4 gratis',
        'Un juego tradicional de la comunidad tiriki del oeste de Kenia, con un tablero A4 imprimible y seis '
        'fichas de papel. Gana quien alinee sus tres fichas por el centro.',
        'Cómo jugar a Shisima',
        ['Recorten las seis fichas o dibujen sus símbolos en trozos de papel. Coloquen tres círculos y tres '
         'triángulos en las marcas punteadas correspondientes. Dejen libres el centro y los otros dos '
         'puntos.',
         'Por turnos, deslicen una ficha propia por una línea hasta un punto libre adyacente, por el borde o '
         'entre el borde y el centro. No se puede saltar, capturar ni compartir un punto.',
         'Gana quien alinee sus tres fichas por el centro, con los extremos opuestos. Tres fichas por el '
         'borde no cuentan. Vuelvan a la posición inicial y cambien quién empieza. Regla opcional de esta '
         'ficha: si cada persona ha hecho 12 movimientos sin que nadie gane, hay empate.']],
 'sw': ['Shisima: mchezo wa jadi wa Kenya wa watu wawili – PDF A4 bila malipo',
        'Mchezo wa jamii ya Watiriki wa magharibi mwa Kenya wenye ubao wa A4 wa kuchapisha na vigae sita vya '
        'karatasi. Panga vigae vyako vitatu kwenye mstari unaopita katikati ili ushinde.',
        'Jinsi ya kucheza Shisima',
        ['Kateni vigae sita au choreni alama kwenye vipande vya karatasi. Wekeni miduara mitatu na pembetatu '
         'tatu kwenye alama za nukta zinazolingana. Acheni kitovu na nafasi nyingine mbili wazi.',
         'Kwa zamu, telezesheni kigae kimoja chenu kwenye mstari hadi nafasi iliyo karibu na iliyo wazi, '
         'pembezoni au kati ya ukingo na kitovu. Msiruke, msiondoe kigae cha mwenzenu, wala msishiriki '
         'nafasi moja.',
         'Mshindi hupanga vigae vyake vitatu kwenye mstari ulionyooka unaopita kitovuni, huku ncha '
         'zikielekeana. Vigae vitatu vya ukingoni havitoshi. Rudisheni vigae na mbadilishe anayeanza. Kanuni '
         'ya hiari ya karatasi hii: kila mtu akifanya hatua 12 bila mshindi, mchezo unaisha kwa sare.']],
 'pt': ['Shisima: jogo de tabuleiro queniano para duas pessoas – PDF A4 grátis',
        'Um jogo tradicional da comunidade tiriki do oeste do Quênia, com tabuleiro A4 para imprimir e seis '
        'peças de papel. Alinhe três peças pelo centro para vencer.',
        'Como jogar Shisima',
        ['Recortem as seis peças ou desenhem os símbolos em pedaços de papel. Coloquem três círculos e três '
         'triângulos nas marcas pontilhadas correspondentes. Deixem livres o centro e os outros dois pontos.',
         'Em turnos, deslizem uma peça própria pela linha até um ponto livre vizinho, pela borda ou entre a '
         'borda e o centro. Não vale saltar, capturar ou compartilhar um ponto.',
         'Ganha quem alinhar as três peças pelo centro, entre pontos opostos. Três peças na borda não valem. '
         'Voltem à posição inicial e troquem quem começa. Regra opcional desta folha: se cada pessoa fizer '
         '12 movimentos sem que ninguém ganhe, considerem empate.']],
 'ar': ['شيسيما: لعبة لوحية كينية لشخصين — ملف A4 مجاني للطباعة',
        'لعبة تقليدية من مجتمع تيريكي في غرب كينيا، بلوحة A4 قابلة للطباعة وست قطع ورقية. يفوز من يصطف بقطعه '
        'الثلاث في خط يمر بالمركز.',
        'كيفية لعب شيسيما',
        ['قصّا القطع الست أو ارسما رموزها على قصاصات ورقية. ضعا ثلاث دوائر وثلاثة مثلثات على العلامات '
         'المنقطة المطابقة، واتركا المركز والنقطتين الأخريين فارغتين.',
         'تناوبا على تحريك قطعة من قطعكما على خط إلى نقطة فارغة مجاورة، حول الحافة أو بينها وبين المركز. لا '
         'قفز ولا أخذ لقطع الخصم ولا اشتراك في نقطة.',
         'يفوز من يرتب قطعه الثلاث في خط مستقيم يمر بالمركز بين نقطتين متقابلتين. ثلاث قطع على الحافة لا '
         'تكفي. أعيدا القطع إلى مواقع البداية وبدّلا من يبدأ. قاعدة اختيارية خاصة بهذه الورقة: إذا حرّك كل '
         'لاعب قطعه 12 مرة ولم يفز أحد، فالنتيجة تعادل.']]}
UI_EXTRA = {
    "en": ("Home", "Categories", "More in this category", "Free low-ink A4 printables in"),
    "zh": ("首页", "分类浏览", "同分类更多作品", "免费省墨 A4 打印分类："),
    "fr": ("Accueil", "Catégories", "Autres fiches dans cette catégorie", "Documents A4 gratuits à imprimer :"),
    "es": ("Inicio", "Categorías", "Más en esta categoría", "Imprimibles A4 gratuitos de"),
    "sw": ("Nyumbani", "Makundi", "Zaidi katika kundi hili", "Vifaa vya bure vya A4 vya"),
    "pt": ("Início", "Categorias", "Mais nesta categoria", "Materiais A4 gratuitos de"),
    "ar": ("الرئيسية", "التصنيفات", "المزيد في هذا التصنيف", "مواد A4 مجانية للطباعة في"),
}
SPEC_LABELS = {
    "en": {
        "ink": "Monochrome vector (ink-saving)",
        "scissors": "Scissors required",
        "no_scissors": "No scissors needed",
        "free": "100% Free / CC0",
    },
    "zh": {
        "ink": "黑白矢量·省墨设计",
        "scissors": "需使用剪刀",
        "no_scissors": "免剪刀（直接折叠）",
        "free": "完全免费·CC0 公共领域",
    },
    "fr": {
        "ink": "Vectoriel monochrome (économiseur d’encre)",
        "scissors": "Ciseaux requis",
        "no_scissors": "Sans ciseaux (pliage direct)",
        "free": "100% gratuit · CC0",
    },
    "es": {
        "ink": "Vectorial monocromo (ahorro de tinta)",
        "scissors": "Tijeras requeridas",
        "no_scissors": "Sin tijeras (plegado directo)",
        "free": "100% gratuito · CC0",
    },
    "sw": {
        "ink": "Picha za mistari meusi na meupe (inaokoa wino)",
        "scissors": "Mikasi inahitajika",
        "no_scissors": "Bila mikasi (kukunja tu)",
        "free": "Bure kabisa · CC0",
    },
    "pt": {
        "ink": "Vetor monocromático (economia de tinta)",
        "scissors": "Tesoura necessária",
        "no_scissors": "Sem tesoura (apenas dobradura)",
        "free": "100% gratuito · CC0",
    },
    "ar": {
        "ink": "رسوم متجهة أحادية اللون (توفير الحبر)",
        "scissors": "يلزم مقص",
        "no_scissors": "بدون مقص (طي مباشر)",
        "free": "مجاني تماماً · CC0",
    },
}
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,95}$", re.I)
ISO_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})")
RTL = {"ar", "fa", "he", "ur"}

def h(value):
    return escape(str(value), quote=True)

def hreflang_code(lang):
    return HREFLANG.get(lang, lang)

def home_href(up, lang):
    return up if lang == "en" else f"{up}?lang={lang}"

def iso_date_from_file(path):
    try:
        ts = path.stat().st_mtime
        return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
    except OSError:
        return None

def item_lastmod(root, item):
    for key in ("updated_at", "created_at"):
        val = item.get(key)
        if isinstance(val, str):
            m = ISO_DATE.match(val.strip())
            if m:
                return m.group(1)
    if isinstance(item.get("path"), str):
        meta_path = root / item["path"] / "meta.json"
        if meta_path.is_file():
            return iso_date_from_file(meta_path)
    return None

def resolve_tracker(docs):
    index_file = docs / "index.html"
    if index_file.is_file():
        m = re.search(r'src="(a4-analytics\.js\?v=\d+)"', index_file.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return "a4-analytics.js?v=22"

def asset(root, raw, suffix):
    if not isinstance(raw, str) or not raw.startswith("printables/") or not raw.endswith(suffix):
        return None
    path = Path(raw)
    if path.is_absolute() or ".." in path.parts or not (root/path).is_file():
        return None
    return quote(path.as_posix(), safe="/-._")

def translated(item, lang, locales):
    values = item.get("i18n", {}).get(lang) or item.get("localized", {}).get(lang) or {}
    legacy = locales["items"].get(lang, {}).get(item["id"], ())
    return tuple(values.get(key) or item.get(key+"_"+lang) or
                 (legacy[i] if i < len(legacy) else "")
                 for i, key in enumerate(("title","summary","instructions")))

def alt_links(links):
    out = "".join(f'<link rel="alternate" hreflang="{h(hreflang_code(lang))}" href="{h(ORIGIN+path)}">\n'
                  for lang, path in links.items())
    if "en" in links:
        out += f'<link rel="alternate" hreflang="x-default" href="{h(ORIGIN+links["en"])}">\n'
    return out

def breadcrumb_html(crumbs, label="Breadcrumb"):
    parts = []
    for idx, (text, href) in enumerate(crumbs):
        if href and idx < len(crumbs) - 1:
            parts.append(f'<li><a href="{h(href)}">{h(text)}</a></li>')
        else:
            parts.append(f'<li aria-current="page">{h(text)}</li>')
    return f'<nav class="discovery-breadcrumb" aria-label="{h(label)}"><ol>{"".join(parts)}</ol></nav>'

def breadcrumb_ld(crumbs_abs):
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": idx, "name": name, "item": url}
            for idx, (name, url) in enumerate(crumbs_abs, 1)
        ],
    }

def document(lang, path, title, desc, body, links, up, image=None, structured=None, recognition=False, directory_analytics=False, include_credit_styles=False, tracker="a4-analytics.js?v=22"):
    exact = ORIGIN + path
    direction = "rtl" if lang in RTL else "ltr"
    og_locale = hreflang_code(lang).replace("-", "_")
    image_meta = (
        f'<meta property="og:image" content="{h(ORIGIN+image)}">\n'
        f'<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:image" content="{h(ORIGIN+image)}">\n'
    ) if image else '<meta name="twitter:card" content="summary">\n'
    twitter_meta = (
        '<meta name="twitter:site" content="@a44world">\n'
        f'<meta name="twitter:title" content="{h(title)}">\n'
        f'<meta name="twitter:description" content="{h(desc)}">\n'
    )
    ld = ('<script type="application/ld+json">'+
          json.dumps(structured,ensure_ascii=False).replace("<",r"\u003c")+"</script>") if structured else ""
    script = f'<script src="{up}page-share.js" defer></script>'
    credit_styles = f'<link rel="stylesheet" href="{up}contributor-recognition.css">' if (include_credit_styles or recognition) else ""
    index_policy = '<meta name="robots" content="noindex">' if recognition else ""
    if include_credit_styles or directory_analytics:
        script += f'\n<script src="{up}{h(tracker)}" defer></script>'
    return f"""<!doctype html>
<html lang="{h(lang)}" dir="{direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(title)} · awesome-A4</title>
<meta name="description" content="{h(desc)}">
{index_policy}
<link rel="canonical" href="{h(exact)}">
{alt_links(links)}<meta property="og:type" content="website">
<meta property="og:site_name" content="awesome-A4">
<meta property="og:locale" content="{h(og_locale)}">
<meta property="og:title" content="{h(title)}">
<meta property="og:description" content="{h(desc)}">
<meta property="og:url" content="{h(exact)}">
{image_meta}{twitter_meta}{ld}
<link rel="stylesheet" href="{up}gallery.css">
<link rel="stylesheet" href="{up}discovery.css">
<link rel="stylesheet" href="{up}page-tools.css">
{credit_styles}
{script}
</head><body><main class="shell discovery-shell">
{body}
</main></body></html>
"""

def write_page(docs, lang, path, title, desc, body, links, up, **extra):
    file = docs/path/"index.html"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(document(lang,path,title,desc,body,links,up,**extra),encoding="utf-8")

class _PilotLinks(HTMLParser):
    """Read only explicit public links and indexability signals."""
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.canonicals = []
        self.links = []
        self.noindex = False
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "html":
            self.lang = attrs.get("lang") or ""
        elif tag == "a":
            self.links.append(attrs.get("href") or "")
        elif tag == "link" and "canonical" in (attrs.get("rel") or "").lower().split():
            self.canonicals.append(attrs.get("href") or "")
        elif tag == "meta" and (attrs.get("name") or "").lower() in ("robots", "googlebot"):
            directives = re.split(r"[\s,]+", (attrs.get("content") or "").lower())
            self.noindex |= "noindex" in directives or "none" in directives


def pilot_sitemap_urls(docs):
    # The homepage link is the publication signal, not the presence of a folder.
    # Partial language catalogues are not full translated browse/ pages.
    index_file = docs / "index.html"
    if not index_file.is_file():
        return []
    candidates = _PilotLinks(index_file.read_text(encoding="utf-8")).links
    result = []
    for route in sorted(set(candidates)):
        match = re.fullmatch(r"language-pilots/([a-z]{2,3})/", route)
        if not match:
            continue
        path = docs / route
        index = path / "index.html"
        if not index.is_file():
            continue
        page = _PilotLinks(index.read_text(encoding="utf-8"))
        if (page.noindex or page.lang.split("-")[0] != match[1] or
                page.canonicals != [ORIGIN + route]):
            continue
        pdfs = [href for href in page.links if href.lower().endswith(".pdf")]
        if not pdfs or any(not re.fullmatch(r"assets/[a-z0-9][a-z0-9-]{0,95}\.pdf", href)
                           for href in pdfs):
            continue
        valid = True
        for href in set(pdfs):
            asset_file = path / href
            if not asset_file.is_file():
                valid = False
                break
            with asset_file.open("rb") as stream:
                if stream.read(5) != b"%PDF-":
                    valid = False
                    break
        if valid:
            result.append(ORIGIN + route)
    return result


def write_llms_files(docs, cat_order, cat_names_en, cat_records_en, pilot_urls, total_works):
    pilot_langs = [u[len(ORIGIN + "language-pilots/"):-1] for u in pilot_urls]
    lines = [
        "# awesome-A4",
        "",
        "> Free, open-source, CC0-1.0 public-domain library of low-ink black-and-white A4 printable PDFs for offline learning, games, paper crafts, pocket books, and practical tools.",
        "",
        "## Core Facts",
        f"- Live site: {ORIGIN}",
        f"- Source repository: {REPO}",
        f"- Verified printables in current build: {total_works}",
        "- Core languages (7): en, zh, fr, es, sw, pt (pt-BR), ar",
        f"- Verified language pilots ({len(pilot_langs)}): {', '.join(pilot_langs) if pilot_langs else 'none'}",
        "- License: Content CC0-1.0 (Public Domain); Code MIT",
        "- Print format: Standard ISO A4 (210 x 297 mm), monochrome ink-saving vector PDFs; compatible with US Letter via Fit to Page (except 1:1 rulers/protractors).",
        "- Official X: https://x.com/a44world",
        "",
        "## Key Entry Points",
        f"- [Interactive Gallery]({ORIGIN})",
        f"- [Plain Low-Data Catalogue (English)]({ORIGIN}browse/en/)",
        f"- [Plain Low-Data Catalogue (Chinese)]({ORIGIN}browse/zh/)",
        f"- [Reading Circle Starter Pack]({ORIGIN}reading-circle/en/)",
        f"- [Volunteer Printing Pilot]({ORIGIN}community-print/en/)",
        f"- [Contributor Programme]({ORIGIN}contribute/en/)",
        f"- [Complete Catalog Markdown]({ORIGIN}llms-full.txt)",
        f"- [XML Sitemap]({ORIGIN}sitemap.xml)",
        "",
        "## Categories (English)",
    ]
    for cid in cat_order:
        items = cat_records_en.get(cid, [])
        if items:
            cname = cat_names_en.get(cid, cid)
            noun = "printable" if len(items) == 1 else "printables"
            lines.append(f"- [{cname} ({len(items)} {noun})]({ORIGIN}category/{cid}/en/)")
    if pilot_langs:
        lines.append("")
        lines.append("## Language Pilots")
        for pl in pilot_langs:
            lines.append(f"- [{pl}]({ORIGIN}language-pilots/{pl}/)")
    (docs / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    full_lines = [
        "# awesome-A4 — Deep Knowledge Base & AI Citation Manifest",
        "",
        f"Source: {ORIGIN} | Repository: {REPO} | License: CC0-1.0 (Public Domain)",
        "Project Mission: Free, open-source, multilingual, ink-saving A4 printables designed for offline learning, education, games, and practical tools.",
        "",
        "## 1. Technical Architecture & Constraints",
        "- **ISO 216 Standard A4 (210 × 297 mm)**: Exact 1:√2 (approx. 1:1.414) aspect ratio. Folding in half produces an identical A5 rectangle, enabling mathematical fold-and-cut booklets (pocket zines), origami crease precision, and 1:1 measurement scales.",
        "- **North American US Letter Compatibility**: US Letter is 8.5 × 11 in (215.9 × 279.4 mm, aspect ratio 1:1.294). For non-1:1 sheets, users in North America can print with 'Fit to Printable Area' enabled without loss of legibility. For true 1:1 measuring tools (rulers, protractors), print at 100% Actual Size on A4 paper.",
        "- **Zero-Digital Barrier (Offline-First)**: Once printed, each sheet operates with zero electricity, zero network, zero login, zero tracking cookies, and zero recurring fees. Ideal for rural classrooms, community libraries, refugee centres, and homeschools.",
        "- **Monochrome Ink-Saving Vector Pipeline**: Crisp pure-black line work (<5% average page ink coverage) optimized for budget thermal and laser monochrome printers.",
        "",
        "## 2. Multilingual Coverage Matrix",
        "- **7 Core Enforced Languages**: English (`en`), Chinese (`zh`), French (`fr`), Spanish (`es`), Kiswahili (`sw`), Portuguese (`pt-BR`), Arabic (`ar`).",
        f"- **Additional Verified Language Pilots ({len(pilot_langs)})**: {', '.join(pilot_langs) if pilot_langs else 'none'}.",
        "",
        "## 3. Pedagogical Taxonomy Across 8 Core Categories",
        "- **01-paper-crafts (Paper Crafts & Origami)**: Hands-on spatial geometry, precision motor control, origami aerodynamics, cut-and-weave patterns.",
        "- **02-games-and-cards (Games, Puzzles & Cards)**: Logic deduction, screen-free cooperative play, arithmetic duels, pen-and-paper grids, Sudoku and mazes.",
        "- **03-public-domain-books (Public Domain Pocket Books)**: 1-sheet 8-page folded pocket booklets (zines) preserving classic timeless literature, fables, and cultural proverbs.",
        "- **04-learning-and-kids (Learning, Science & Kids)**: Early childhood numeracy, arithmetic drills, analog clock reading, botanical field notes, handwriting guides.",
        "- **05-productivity-templates (Productivity & Paper Templates)**: Focus and time management tools, Cornell note systems, 5mm dot grids, monthly planners, community lending cards.",
        "- **06-life-and-emergency (Everyday Life & Emergency Guides)**: Essential knots, checklists, kitchen charts, everyday reference guides.",
        "- **07-math-code-makers (Math, Code & Maker Tools)**: 1:1 true-scale measurement rulers, 180° protractors, 3D Platonic polyhedron fold-and-glue nets, coordinate systems.",
        "- **08-art-and-mindfulness (Art, Coloring & Mindfulness)**: Symmetric procedural geometric mandalas, stress reduction, mindful coloring, storytelling panels.",
        "",
        "## 4. Full Printable Directory (English Edition)",
        "",
    ]
    for cid in cat_order:
        items = cat_records_en.get(cid, [])
        if not items:
            continue
        cname = cat_names_en.get(cid, cid)
        full_lines.append(f"### {cname} ({len(items)} works)")
        full_lines.append("")
        for v in items:
            full_lines.append(
                f"- **{v['title']}** ({v['size']}): {v['desc']} — [Details]({ORIGIN}{v['path']}) | [PDF]({ORIGIN}{v['pdf']})"
            )
        full_lines.append("")
    (docs / "llms-full.txt").write_text("\n".join(full_lines), encoding="utf-8")


def build_discovery(root, catalog):
    docs = root/"docs"
    tracker = resolve_tracker(docs)
    locale_source = (docs/"gallery-locales.js").read_text(encoding="utf-8")
    match = re.search(r"window\.A4_LOCALES\s*=\s*(\{.*\})\s*;",locale_source,re.S)
    if not match:
        raise ValueError("Gallery locale catalogue is not available")
    locales=json.loads(match[1])
    public_credits=load_public_credits(root)
    cat_meta_file = root / "scripts" / "categories.json"
    cat_order = [c["id"] for c in json.loads(cat_meta_file.read_text(encoding="utf-8"))] if cat_meta_file.is_file() else []
    records={lang:[] for lang in WORDS}
    cat_records={}
    works={}
    work_books=[]
    sitemap_entries={}

    def add_sitemap(url, lastmod=None):
        prev = sitemap_entries.get(url)
        if prev is None or (lastmod and (prev == "" or lastmod > prev)):
            sitemap_entries[url] = lastmod or ""

    add_sitemap(ORIGIN, iso_date_from_file(docs / "index.html") if (docs / "index.html").is_file() else None)

    for item in catalog["items"]:
        slug=item["id"]
        if slug in HOLD or not SLUG.fullmatch(slug) or item.get("license") not in LICENSES:
            continue
        category = item.get("category") if isinstance(item.get("category"), str) and SLUG.fullmatch(item.get("category")) else ""
        lastmod = item_lastmod(root, item)
        book={}
        for lang,words in WORDS.items():
            editions=item.get("editions",{})
            ed=editions.get(lang) or editions.get("universal")
            if not ed:
                continue
            universal=ed is editions.get("universal")
            title,summary,instructions=translated(item,lang,locales)
            pdf=asset(root,ed.get("pdf"),".pdf")
            if not all((title,summary,pdf)):
                continue
            image=asset(root,ed.get("preview"),".png")
            source=asset(root,item["path"]+"/sources.md",".md")
            guide = None
            if (slug == "take-turns-listening-with-bedtime-cards" and
                    not universal and item.get("pages") == 6 and item.get("print_mode") == "single-sided"):
                title, summary, heading, paragraphs = BEDTIME_GUIDE[lang]
                guide = (heading, paragraphs)
            elif (slug == "find-evidence-in-a-short-story" and
                    not universal and item.get("pages") == 1 and item.get("print_mode") == "single-sided"):
                title, summary, heading, paragraphs = EVIDENCE_GUIDE[lang]
                guide = (heading, paragraphs)
            elif (slug == "one-story-four-windows" and
                    not universal and item.get("pages") == 1 and item.get("print_mode") == "single-sided"):
                title, summary, heading, paragraphs = STORY_PICTURE_GUIDE[lang]
                guide = (heading, paragraphs)
            elif (slug == "line-three-through-the-center-in-shisima" and
                    not universal and item.get("pages") == 1 and item.get("print_mode") == "single-sided"):
                title, summary, heading, paragraphs = SHISIMA_GUIDE[lang]
                guide = (heading, paragraphs)
            elif (slug == "check-printed-kits-for-missing-and-duplicate-pages" and
                    not universal and item.get("pages") == 1 and item.get("print_mode") == "single-sided"):
                title, summary, heading, paragraphs = KIT_QA_GUIDE[lang]
                guide = (heading, paragraphs)
            book[lang]=dict(slug=slug,category=category,path=f"works/{slug}/{lang}/",title=title,desc=summary,guide=guide,
                            instructions=instructions,pdf=pdf,image=image,universal=universal,lastmod=lastmod,
                            size=f"{max(1, round((root / pdf).stat().st_size / 1024))} KiB",
                            source=REPO+"blob/main/"+source if source else REPO+"tree/main/"+quote(item["path"],safe="/-._"))
        paths={lang:v["path"] for lang,v in book.items()}
        for lang,v in book.items():
            records[lang].append(v)
            if category:
                cat_records.setdefault(category, {l: [] for l in WORDS})[lang].append(v)
        if paths:
            works[slug]=paths
            work_books.append((item, slug, category, book, paths))
            # Clear the generated slug (only paths owned by this generator).
            work_dir=docs/"works"/slug
            if work_dir.exists():
                shutil.rmtree(work_dir)

    all_cats = [c for c in cat_order if c in cat_records] + sorted(c for c in cat_records if c not in cat_order)
    cat_paths_map = {
        cid: {lang: f"category/{cid}/{lang}/" for lang in WORDS if cat_records[cid][lang]}
        for cid in all_cats
    }

    for item, slug, category, book, paths in work_books:
        for lang,v in book.items():
            w=WORDS[lang]; ui=locales["chrome"][lang]; home_lbl, _, more_lbl, _ = UI_EXTRA[lang]
            exact=ORIGIN+v["path"]; up="../../../"
            cat_name = locales.get("categories", {}).get(lang, {}).get(category, "") if category else ""
            cat_rel = f"category/{category}/{lang}/" if (category and lang in cat_paths_map.get(category, {})) else ""
            crumbs_rel = [(home_lbl, home_href(up, lang)), (w[1], f"{up}browse/{lang}/")]
            crumbs_abs = [(home_lbl, ORIGIN), (w[1], f"{ORIGIN}browse/{lang}/")]
            if cat_name and cat_rel:
                crumbs_rel.append((cat_name, up + cat_rel))
                crumbs_abs.append((cat_name, ORIGIN + cat_rel))
            crumbs_rel.append((v["title"], None))
            crumbs_abs.append((v["title"], exact))

            specs = SPEC_LABELS.get(lang, SPEC_LABELS["en"])
            fact = ["A4 · 210 × 297 mm", f'{item["pages"]} {ui["page"] if item["pages"]==1 else ui["pages"]}']
            if item.get("orientation") in ("portrait","landscape"):
                fact.append(w[12] if item["orientation"]=="portrait" else w[13])
            if item.get("print_mode") in ("single-sided","double-sided"):
                fact.append(w[14] if item["print_mode"]=="single-sided" else w[15])
            if v["universal"]:
                fact.append(w[10])
            if item.get("ink_friendly"):
                fact.append(specs["ink"])
            tools_list = item.get("tools_needed", [])
            if any("scissors" in str(t).lower() for t in tools_list):
                fact.append(specs["scissors"])
            elif tools_list and any(t == "none" for t in tools_list):
                fact.append(specs["no_scissors"])
            fact.append(specs["free"])
            facts="".join(f"<li>{h(term)}</li>" for term in fact)
            text=(f'<section><h2>{h(w[5])}</h2><p>{h(v["instructions"])}</p></section>' if v["instructions"] else "")
            if v["guide"]:
                heading, paragraphs = v["guide"]
                text += f'<section><h2>{h(heading)}</h2><ol>' + "".join(f'<li>{h(line)}</li>' for line in paragraphs) + '</ol></section>'
            preview_alt = PREVIEW_ALT.get((slug, lang), w[11]) if not v["universal"] else w[11]
            preview=(f'<figure class="discovery-preview"><img src="{up}{h(v["image"])}" alt="{h(preview_alt)}" loading="lazy" decoding="async"></figure>' if v["image"] else "")
            tools = page_tools(paths,lang,up,exact,v["title"])
            display_name=public_credits.get(slug)
            credit=(f'<p class="work-contributor"><span>{h(RECOGNITION[lang][0])}</span> '
                    f'<bdi dir="auto">{h(display_name)}</bdi></p>') if display_name else ""

            related_html = ""
            if category and len(cat_records.get(category, {}).get(lang, [])) > 1:
                peers = cat_records[category][lang]
                idx = next((i for i, p in enumerate(peers) if p["slug"] == slug), 0)
                picks = [peers[(idx + offset) % len(peers)] for offset in range(1, min(7, len(peers)))]
                rel_items = "".join(f'<li><a href="{up}{h(p["path"])}">{h(p["title"])}</a></li>' for p in picks)
                cat_heading = f'{more_lbl}: {cat_name}' if cat_name else more_lbl
                related_html = f'<section class="discovery-related"><h2>{h(cat_heading)}</h2><ul>{rel_items}</ul></section>'

            body=f"""<header class="discovery-bar"><a class="brand" href="{home_href(up, lang)}">awesome-A4</a><a class="quiet" href="{up}browse/{lang}/">{h(w[1])}</a>{tools}</header>
{breadcrumb_html(crumbs_rel)}
<article><h1>{h(v['title'])}</h1>{credit}<p class="discovery-lead">{h(v['desc'])}</p><ul class="discovery-facts">{facts}</ul>
<div class="discovery-actions"><a class="primary" href="{up}{h(v['pdf'])}" download>{h(ui['download'])} · <bdi>{h(v['size'])}</bdi></a>
</div>
<details class="discovery-copy"><summary>{h(w[4])}</summary><input readonly aria-label="{h(w[4])}" value="{h(exact)}"></details>
{preview}{text}
<p class="discovery-credits"><a href="{h(v['source'])}">{h(w[6])}</a> · <a rel="license" href="{h(LICENSES[item['license']])}">{h(w[7])}: <bdi>{h(item['license'])}</bdi></a></p>
{related_html}
</article>"""
            cat_id = category or item.get("category", "")
            work_types = ["CreativeWork"]
            extra_props = {
                "material": "A4 Paper (80 gsm)",
                "size": "210 mm × 297 mm",
                "isFamilyFriendly": True,
            }
            if cat_id in ("04-learning-and-kids", "07-math-code-makers"):
                work_types.append("LearningResource")
                extra_props.update({
                    "learningResourceType": "Worksheet",
                    "educationalLevel": "Primary Education / Beginner",
                    "educationalUse": "Printable Worksheet / Classroom Activity",
                    "teaches": v["title"],
                    "audience": {"@type": "EducationalAudience", "educationalRole": "student"},
                })
            elif cat_id == "01-paper-crafts":
                work_types.append("HowTo")
                has_scissors = any("scissors" in str(t).lower() for t in item.get("tools_needed", []))
                extra_props.update({
                    "estimatedCost": {"@type": "MonetaryAmount", "currency": "USD", "value": "0"},
                    "supply": [{"@type": "HowToSupply", "name": "1 sheet of A4 paper (210 × 297 mm)"}],
                    "tool": [{"@type": "HowToTool", "name": "Scissors" if has_scissors else "None (folding only)"}],
                })
                if v["instructions"]:
                    raw_steps = [s.strip() for s in re.split(r"(?:\r?\n|\b\d+[\.\)]\s+)", v["instructions"]) if s.strip()]
                    if raw_steps:
                        extra_props["step"] = [
                            {"@type": "HowToStep", "position": s_idx, "name": f"Step {s_idx}", "text": s_text}
                            for s_idx, s_text in enumerate(raw_steps[:8], 1)
                        ]
            elif cat_id == "02-games-and-cards":
                work_types.append("Game")
                extra_props.update({
                    "numberOfPlayers": {"@type": "QuantitativeValue", "minValue": 1, "maxValue": 4},
                    "gameItem": ["A4 Printed Game Sheet", "Pencil or Pen"],
                })

            work_entity = {
                "@type": work_types,
                "@id": exact + "#work",
                "name": v["title"],
                "description": v["desc"],
                "url": exact,
                "inLanguage": hreflang_code(lang),
                "isAccessibleForFree": True,
                "license": LICENSES[item["license"]],
                "publisher": {"@id": ORG_ID},
                "isPartOf": {"@id": SITE_ID},
                "encoding": {"@type": "MediaObject", "contentUrl": ORIGIN+v["pdf"], "encodingFormat": "application/pdf"},
                **extra_props,
            }
            if v["image"]:
                work_entity["image"] = ORIGIN + v["image"]
            structured = {"@context": "https://schema.org", "@graph": [work_entity, breadcrumb_ld(crumbs_abs)]}
            write_page(docs,lang,v["path"],v["title"],v["desc"],body,paths,up,image=v["image"],structured=structured,include_credit_styles=True,tracker=tracker)
            add_sitemap(exact, v["lastmod"])

    cat_root = docs / "category"
    if cat_root.exists():
        shutil.rmtree(cat_root)
    cat_count = 0
    for cid in all_cats:
        cpaths = cat_paths_map[cid]
        for lang, path in cpaths.items():
            w=WORDS[lang]; ui=locales["chrome"][lang]; home_lbl, cats_lbl, _, desc_prefix = UI_EXTRA[lang]
            up = "../../../"
            exact = ORIGIN + path
            cat_name = locales.get("categories", {}).get(lang, {}).get(cid, cid)
            items = cat_records[cid][lang]
            cat_desc = f"{desc_prefix} {cat_name} ({len(items)}). {ui['intro']}"
            if len(cat_desc) > 155:
                cat_desc = f"{desc_prefix} {cat_name} ({len(items)})."
            crumbs_rel = [(home_lbl, home_href(up, lang)), (w[1], f"{up}browse/{lang}/"), (cat_name, None)]
            crumbs_abs = [(home_lbl, ORIGIN), (w[1], f"{ORIGIN}browse/{lang}/"), (cat_name, exact)]
            sibling_nav = "".join(
                f'<span class="discovery-cat-current" aria-current="page">{h(locales.get("categories",{}).get(lang,{}).get(c,c))}</span>'
                if c == cid else
                f'<a href="{up}category/{h(c)}/{lang}/">{h(locales.get("categories",{}).get(lang,{}).get(c,c))}</a>'
                for c in all_cats if lang in cat_paths_map.get(c, {})
            )
            entries = "".join(
                f'<li><a href="{up}{h(v["path"])}">{h(v["title"])}</a> · <a href="{up}{h(v["pdf"])}" download>{h(ui["download"])} · <bdi>{h(v["size"])}</bdi></a><p>{h(v["desc"])}</p></li>'
                for v in items
            )
            tools = page_tools(cpaths, lang, up, exact, cat_name)
            body = f"""<header class="discovery-bar"><a class="brand" href="{home_href(up, lang)}">awesome-A4</a><a class="quiet" href="{up}browse/{lang}/">{h(w[1])}</a>{tools}</header>
{breadcrumb_html(crumbs_rel)}
<h1>{h(cat_name)}</h1>
<p class="discovery-lead">{h(cat_desc)}</p>
<nav class="discovery-cats" aria-label="{h(cats_lbl)}">{sibling_nav}</nav>
<ul class="discovery-list">{entries}</ul>"""
            item_list = {
                "@type": "ItemList",
                "numberOfItems": len(items),
                "itemListElement": [
                    {"@type": "ListItem", "position": idx, "name": v["title"], "url": ORIGIN + v["path"]}
                    for idx, v in enumerate(items, 1)
                ],
            }
            structured = {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "CollectionPage",
                        "@id": exact + "#collection",
                        "name": cat_name,
                        "description": cat_desc,
                        "url": exact,
                        "inLanguage": hreflang_code(lang),
                        "isPartOf": {"@id": SITE_ID},
                        "publisher": {"@id": ORG_ID},
                        "mainEntity": item_list,
                    },
                    breadcrumb_ld(crumbs_abs),
                ],
            }
            first_img = next((v["image"] for v in items if v["image"]), None)
            write_page(docs, lang, path, f"{cat_name} · {w[8]}", cat_desc, body, cpaths, up,
                       image=first_img, structured=structured, directory_analytics=True, tracker=tracker)
            cat_lastmod = max((v["lastmod"] for v in items if v["lastmod"]), default=None)
            add_sitemap(exact, cat_lastmod)
            cat_count += 1

    reading_circle = {
        lang: f"reading-circle/{lang}/"
        for lang in WORDS
        if (docs / "reading-circle" / lang / "index.html").is_file()
    }
    for path in reading_circle.values():
        add_sitemap(ORIGIN + path, iso_date_from_file(docs / path / "index.html"))

    dirs={lang:f"browse/{lang}/" for lang in WORDS if records[lang]}
    for lang,path in dirs.items():
        w=WORDS[lang]; ui=locales["chrome"][lang]; home_lbl, cats_lbl, _, _ = UI_EXTRA[lang]; up="../../"
        exact = ORIGIN + path
        cat_links_html = ""
        cat_list_ld = []
        sections_html = ""
        lang_cats = [c for c in all_cats if cat_records.get(c, {}).get(lang)]
        if lang_cats:
            cat_links_html = (
                f'<nav class="discovery-cats" aria-label="{h(cats_lbl)}">'
                + "".join(
                    f'<a href="{up}category/{h(c)}/{lang}/">{h(locales.get("categories",{}).get(lang,{}).get(c,c))} ({len(cat_records[c][lang])})</a>'
                    for c in lang_cats
                )
                + "</nav>"
            )
            for pos, c in enumerate(lang_cats, 1):
                cname = locales.get("categories", {}).get(lang, {}).get(c, c)
                cat_list_ld.append({"@type": "ListItem", "position": pos, "name": cname, "url": f"{ORIGIN}category/{c}/{lang}/"})
                c_entries = "".join(
                    f'<li><a href="{up}{h(v["path"])}">{h(v["title"])}</a> · <a href="{up}{h(v["pdf"])}" download>{h(ui["download"])} · <bdi>{h(v["size"])}</bdi></a><p>{h(v["desc"])}</p></li>'
                    for v in cat_records[c][lang]
                )
                sections_html += f'<section class="discovery-group"><h2><a href="{up}category/{h(c)}/{lang}/">{h(cname)}</a></h2><ul class="discovery-list">{c_entries}</ul></section>'
            uncat = [v for v in records[lang] if not v["category"]]
            if uncat:
                u_entries = "".join(
                    f'<li><a href="{up}{h(v["path"])}">{h(v["title"])}</a> · <a href="{up}{h(v["pdf"])}" download>{h(ui["download"])} · <bdi>{h(v["size"])}</bdi></a><p>{h(v["desc"])}</p></li>'
                    for v in uncat
                )
                sections_html += f'<ul class="discovery-list">{u_entries}</ul>'
        else:
            entries="".join(
                f'<li><a href="{up}{h(v["path"])}">{h(v["title"])}</a> · <a href="{up}{h(v["pdf"])}" download>{h(ui["download"])} · <bdi>{h(v["size"])}</bdi></a><p>{h(v["desc"])}</p></li>'
                for v in records[lang])
            sections_html = f'<ul class="discovery-list">{entries}</ul>'

        tools = page_tools(dirs,lang,up,exact,w[8])
        reading_link = (
            f'<p><a href="{up}{h(reading_circle[lang])}">{h(READING_CIRCLE_LABEL[lang])}</a></p>'
            if lang in reading_circle else ""
        )
        crumbs_abs = [(home_lbl, ORIGIN), (w[8], exact)]
        collection_entity = {
            "@type": "CollectionPage",
            "@id": exact + "#collection",
            "name": w[8],
            "description": ui["intro"],
            "url": exact,
            "inLanguage": hreflang_code(lang),
            "isPartOf": {"@id": SITE_ID},
            "publisher": {"@id": ORG_ID},
        }
        if cat_list_ld:
            collection_entity["mainEntity"] = {"@type": "ItemList", "numberOfItems": len(cat_list_ld), "itemListElement": cat_list_ld}
        structured = {"@context": "https://schema.org", "@graph": [collection_entity, breadcrumb_ld(crumbs_abs)]}
        body=f"""<header class="discovery-bar"><a class="brand" href="{home_href(up, lang)}">awesome-A4</a><a class="quiet" href="{home_href(up, lang)}">{h(w[9])}</a>{tools}</header>
<h1>{h(w[8])}</h1>{reading_link}{cat_links_html}{sections_html}"""
        write_page(docs,lang,path,w[8],ui["intro"],body,dirs,up,structured=structured,directory_analytics=True,tracker=tracker)
        browse_lastmod = max((v["lastmod"] for v in records[lang] if v["lastmod"]), default=None)
        add_sitemap(exact, browse_lastmod)

    rankings={lang:f"recognition/{lang}/" for lang in RECOGNITION}
    for lang in rankings:
        write_ranking(docs, lang, tracker=tracker) if "tracker" in write_ranking.__code__.co_varnames else write_ranking(docs, lang)
    manifest={"works":works,"directories":dirs,"categories":cat_paths_map,"strings":{lang:w[:2] for lang,w in WORDS.items()},
              "recognition":{lang:{"path":path,"label":RECOGNITION[lang][1],"byline":RECOGNITION[lang][0]}
                             for lang,path in rankings.items()}}
    (docs/"discovery-data.js").write_text("window.A4_DISCOVERY = "+json.dumps(manifest,ensure_ascii=False)+";\n",encoding="utf-8")

    for lang in WORDS:
        pilot_path = f"community-print/{lang}/"
        if (docs / pilot_path / "index.html").is_file():
            add_sitemap(ORIGIN + pilot_path, iso_date_from_file(docs / pilot_path / "index.html"))
    for lang in WORDS:
        path = f"contribute/{lang}/"
        if (docs / path / "index.html").is_file():
            add_sitemap(ORIGIN + path, iso_date_from_file(docs / path / "index.html"))

    verified_pilots = pilot_sitemap_urls(docs)
    for purl in verified_pilots:
        rel_pilot = purl[len(ORIGIN):]
        add_sitemap(purl, iso_date_from_file(docs / rel_pilot / "index.html"))

    write_llms_files(
        docs,
        all_cats,
        locales.get("categories", {}).get("en", {}),
        {c: cat_records[c]["en"] for c in all_cats},
        verified_pilots,
        len(works),
    )

    ns="http://www.sitemaps.org/schemas/sitemap/0.9"; ET.register_namespace("",ns)
    tag=lambda s:"{"+ns+"}"+s
    xml=ET.Element(tag("urlset"))
    for url in sorted(sitemap_entries):
        node = ET.SubElement(xml, tag("url"))
        ET.SubElement(node, tag("loc")).text = url
        if sitemap_entries[url]:
            ET.SubElement(node, tag("lastmod")).text = sitemap_entries[url]
    ET.ElementTree(xml).write(docs/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    print(f"Discovery: {sum(map(len,works.values()))} work pages, {cat_count} category pages, {len(dirs)} directory pages, {len(verified_pilots)} pilot routes.")
    return manifest


if __name__=="__main__":
    root=Path(__file__).resolve().parent.parent
    build_discovery(root,json.loads((root/"docs/catalog.json").read_text(encoding="utf-8")))
