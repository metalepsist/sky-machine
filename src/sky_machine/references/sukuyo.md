# Sukuyo (宿曜, 숙요) — interpretation guide

Sukuyo gives every day one of 27 lodges (宿) and reads a person from the lodge of the day of birth, the
**birth lodge** (本命宿, 본명숙). Two people are compared by how many lodges lie between theirs. It came from
Indian nakshatra astrology through the *Xiuyao jing* (宿曜經, 숙요경, translated in China in the 8th century), which
Kukai brought to Japan in 806. What people know today as sukuyo compatibility is a **modern Japanese form** of it.

Engine modes: `sukuyo` (birth lodge), `sukuyo_compatibility` (two people). `"sukuyo"` can also be listed in
`systems` for a natal chart. Choosing dates and the ryohan periods (凌犯期間, 능범 기간) are not included: say so
if asked, and do not work them out yourself.

---

## 1. Before you read

- Only the **date of birth** is needed for the birth lodge. Do not ask for the time. Everyone born on the same day has the same lodge.
- Relay `warnings` first. Each one means that the lodge can be another, and `other_lodge` says which:

| `rule` | What is open | What to say |
| --- | --- | --- |
| `leap_month` | A leap month is counted like the month before it. Other ways exist, such as counting it like the next | Give the lodge, name the other in one sentence |
| `birthplace` | Born abroad, the date in Japan was another at that moment; or no time zone was given | Give the lodge of the local date and name the other. With no time zone, ask where they were born only if it may have been abroad |
| `midnight` | Born within 10 minutes of midnight | Ask for the date on the birth record |
| `leap_month_2033` | The old calendar's rules fail from 2033-08-25 to 2034-02-18 | Name both lodges |
| `tokyo_time` | The month that began on 1884-04-26 (25 April by today's Japanese time) | Name both lodges |
| `future_new_moon` | Four months after 2044 whose new moon is too close to midnight | Name both lodges |

- **It is not the real Moon.** The lodge comes from a table in the calendar. On most days the Moon in the sky is
  in another lodge. Never mix it with the nakshatra: for the real Moon use the Vedic chart (`vedic.md`), as a
  separate reading. Nor is it the Chinese 28-lodge day count, which has the ox lodge 牛 and gives other names.
- Another site shows another lodge? The usual reasons: it uses the Chinese calendar, the real Moon, 28 lodges, or
  another rule for leap months. Compare two people only by the same method.
- Some tools go by the Moon's angle at the time of birth. That lodge is in `moon_angle_reference`: see section 7.

## 2. What is old and what is modern

Keep the two apart. A character reading (form in section 3) is in our own words and does not mark them; everywhere else
say which is which. The output does it with the keys `classic` and `modern`.

| | In the *Xiuyao jing* | Modern Japanese sukuyo |
| --- | --- | --- |
| Birth lodge from the lunar date | yes | yes, the same table |
| Character of each lodge | yes, one or two blunt lines | longer descriptions; where their lines come from was not traced for this guide |
| Nine seats counted from one's own lodge, three times round | yes | yes |
| Looking from both sides | yes: "see which lodge they are for you, and which you are for them" | often shortened to one name for the pair |
| Good or bad to befriend | 栄 安 成 友 親 good, the others not | softened, or turned into rankings |
| Six named pairs (栄親, 安壊 …) | not found in the text | yes |
| Near, middle, far distance | not found in the text | yes |
| "A bond from a past life" for 業 and 胎 | not found in the text | yes |
| A score or percentage | no | some sites; not here |

"Not found" means: not in the Chinese text that was read for this guide.

## 3. The 27 lodges

The *Xiuyao jing* sorts them into seven temperaments (`classic_temperament`; not for 胃, see below). The third column sums up its lines on people born under each lodge; the last is a **suggested
wording for today**, not a quotation. The old lines are harsh: use them as background, never as a verdict.

| Lodge | Temperament | Old text, summed up | Say it today as |
| --- | --- | --- | --- |
| 昴 묘 | firm and mild | loves learning, fine bearing, eloquent, close with money | cultivated, good with words, careful with what they own |
| 畢 필 | steady | wealth, generous, few words, a mind that is not easily moved | calm and reliable, goes at their own pace |
| 觜 자 | gentle | well spoken of, discreet, neat, courteous | tactful, thinks before speaking |
| 参 삼 | fierce | stubborn, quick to anger, sharp-tongued, unafraid | direct and brave, does better with a pause before the reply |
| 井 정 | light, or plain and even | money comes and goes, cares for affection and name, gets out of trouble | clear-headed, lands on their feet, watches the budget |
| 鬼 귀 | quick | upright, learned, able to manage | curious and capable, fair-minded |
| 柳 유 | fierce | gives freely, will not be pushed, absorbed in love affairs, hard to read | passionate and loyal, needs to choose for themselves |
| 星 성 | forceful | competitive, hard to rein in, well known, devout | driven, keeps going, learns to let others win too |
| 張 장 | forceful | speech that pleases, well liked, little wealth or strategy of their own | a natural host, leaves the accounts to someone careful |
| 翼 익 | steady | generous, travels, speaks calmly, loves music | even-tempered, broad outlook, high standards |
| 軫 진 | quick | possessions, travels, seldom ill, can be jealous | lively and mobile, says early when something hurts |
| 角 각 | gentle | good at business, skilful hands, pleases people | handy and likeable |
| 亢 항 | light, or plain and even | leads, argues well, tidy, strong-minded | principled, speaks up for the group |
| 氐 저 | firm and mild | understanding, good, clever, wealthy, a large household | practical and warm, strong staying power |
| 房 방 | gentle | dignity, family, money, brings honour to the home | well supported, shares good luck |
| 心 심 | fierce | loved in a group, honoured by those above, sides with the good | reads people well, needs a place to be honest |
| 尾 미 | fierce | stores provisions, close with money, argues | persistent, a specialist, lets small disputes go |
| 箕 기 | forceful | travels far, hardy, strong appetites | bold and tough, takes care of rest |
| 斗 두 | steady | many skills, good company, reaches wealth | ambitious in a quiet way, chooses good friends |
| 女 여 | light, or plain and even | strong mind, keeps the rules, diligent, honours the family | conscientious, builds slowly |
| 虚 허 | light, or plain and even | stores, long-lived, much joy in the end | plans ahead, prefers an unforced way |
| 危 위 | light, or plain and even | bold, hardy, friendships that do not last, quick temper | sociable and free, has to tend friendships on purpose |
| 室 실 | forceful | hot-tempered, takes what they want, no fear of the dark | full of energy, checks that others are coming along |
| 壁 벽 | steady | careful, thrifty, favoured by those above, gives to good causes | a quiet support that people rely on |
| 奎 규 | gentle | inherits and earns, spends and earns again, generous, wanders | open-handed, follows good people, finishes one thing first |
| 婁 누 | quick | many skills, knows remedies, conscientious at work | organised and helpful |
| 胃 위 | not settled: the lists differ | bold, strong appetites, many followers and many opponents | independent and forceful, picks battles |

Two different lodges are both 위 in Korean, 危 and 胃: always write the character. The table is an overview. For anything about
a person go to the file of the lodge, not to the table and not to a memory of some book.

### Source files for single lodges

Every lodge has a file with the old text itself:

- steady 安重: 畢 `sukuyo-lodge-02-hitsu.md`, 翼 `sukuyo-lodge-10-yoku.md`, 斗 `sukuyo-lodge-19-to.md`, 壁 `sukuyo-lodge-24-heki.md`
- gentle 和善: 觜 `sukuyo-lodge-03-shi.md`, 角 `sukuyo-lodge-12-kaku.md`, 房 `sukuyo-lodge-15-bo.md`, 奎 `sukuyo-lodge-25-kei.md`
- firm and mild 剛柔: 昴 `sukuyo-lodge-01-bo.md`, 氐 `sukuyo-lodge-14-tei.md`
- fierce 毒害: 参 `sukuyo-lodge-04-shin.md`, 柳 `sukuyo-lodge-07-ryu.md`, 心 `sukuyo-lodge-16-shin.md`, 尾 `sukuyo-lodge-17-bi.md`
- forceful 猛惡: 星 `sukuyo-lodge-08-sei.md`, 張 `sukuyo-lodge-09-cho.md`, 箕 `sukuyo-lodge-18-ki.md`, 室 `sukuyo-lodge-23-shitsu.md`
- quick 急速: 鬼 `sukuyo-lodge-06-ki.md`, 軫 `sukuyo-lodge-11-shin.md`, 婁 `sukuyo-lodge-26-ro.md`
- light, or plain and even 輕躁: 井 `sukuyo-lodge-05-sei.md`, 亢 `sukuyo-lodge-13-ko.md`, 女 `sukuyo-lodge-20-jo.md`,
  虚 `sukuyo-lodge-21-kyo.md`, 危 `sukuyo-lodge-22-ki.md`
- not settled: 胃 `sukuyo-lodge-27-i.md`

Read the file only for a lodge that is in the reading (both for a pair), and go by it rather than by the table row. With
the MCP tool or the REST address for references, ask for the file name without `.md`. If a file cannot be opened, use the
table, and if asked for the original text say that you could not open it.

The files do not repeat the rules for using them; these hold for all. Each file keeps four layers apart (the table of people after them is not one):

| Layer | What it is | Use it for |
| --- | --- | --- |
| 1 Chinese text | A manuscript of 1817; the punctuation was added for these files and is not in it. 〔n〕 points to the list of characters that differ in the other text, **미정** marks what is not settled | when the user asks for the original, and to check a claim. Quote only what stands there, and name the uncertain characters |
| 2 Korean translation | Our own, as harsh as the original | the same; when a line is quoted, say it is the old text and not a verdict |
| 3 Nakshatra | An Indian text on people born with the **real** Moon there; most people of the lodge were not | only when the user asks about the nakshatra. **Never** a reason for anything about the person, never blended with the birth lodge. The user's own nakshatra comes from the Vedic chart |
| 4 Reading for today | This guide's own wording, each line with the phrase it rests on. The column 지나칠 때 (when it goes too far) is not in the old text at all | the reading itself: two or three points, in the user's language and in your own words, tied together, not the rows copied. Do not call it the old text. The list 말하지 않는다 (do not say) is binding |

- **Bold** in layers 1 and 2 is about people born under the lodge. All the rest is about what to do on a day of that
  lodge: it says nothing about a person, and is not for choosing a date.
- Lines on wealth, children, rank or fame are old compliments, never a forecast.
- **현대 일본의 해석.** The file of 柳, and no other, has a part with this name in layer 4: what a Japanese site says about the lodge today, in our
  words. It is not in the *Xiuyao jing*. A character reading may use it like the rows, without its source and never as an old saying. Asked
  whether it is in the old text, say no, that it is a modern Japanese reading, and name the site. Never carry it to another lodge.
- **Class names.** A character reading writes the name beside the lodge (see the form below) and says nothing more about it: no
  meaning, no "it is not a verdict", no notice that the old text has a harsh line. Everything below is for a user who asks about the name or
  the original. The paragraph 물을 때 밝힌다 in the file has the facts.
  - Harsh, 毒害 (참 参, 유 柳, 심 心, 미 尾) and 猛惡 (성 星, 장 張, 기 箕, 실 室): asked, say straight what the characters mean (毒 poison, 害
    harm; 猛 fierce, 惡 evil), that it is an old sorting of the lodges and not a verdict on the person, and that the old text also has a harsh
    line about people born in the class. Not "a strong class", not the engine's English gloss in its place, never "only a name" or "only about
    days". Quote that line (1-나) when they ask for more, and show it whole when they ask for the original. In 参 and 室 the lodge's own
    entry is harsh too: say that as well. Do not frighten.
  - Where the lines on people are good and the class is harsh (心, 張), say when asked that the text gives no reason. Offer none: no hidden
    side, no "it means strength".
  - Two sides, 輕躁 (정 井, 항 亢, 여 女, 허 虚, 위 危): the old text says that people born in it are light and shallow, "or else" plain and even.
    Asked, give the meaning (light and restless) and both halves. Do not choose one for the user, not even from the other lines of the lodge.
  - Never a judgement of the user or a partner, asked or not: not "you are harmful", not "a cruel side", not a reason to be careful of
    someone. No trait comes from the class name.
  - In a compatibility reading name the class only if you describe that person's character. Then the character reading's silence does not
    hold: add its meaning, both halves for 輕躁, and that it is an old sorting and not a verdict.
- **胃: no class.** The books put 위 胃 in different groups. A character reading writes `위숙(胃)` without a class, and is taken from the lodge's own entry
  alone. The engine gives 急速 (quick) as its `classic_temperament`, after one list out of four: never pass that on as the person's group, and
  take nothing from the lines on 急速 or 猛惡. Name the groups only when asked, and then all four lists.
- **Two people, two files.** Each file speaks of one person, never of the pair. What is between them comes from the seats and the pair (sections 4
  and 5) alone: not from two classes set side by side ("two harsh ones clash", "a fierce one and a light one"), and not from a harsh
  line of either file. Say of each what they may bring and need, in the same tone and at the same length for both.
- **One thing to try: choose.** Each file has two or three, each with its situation (해볼 것). Give one. Take the one that fits what the
  user told you; if they told nothing, the one that belongs to the point you made most of, not the first by habit. Say it in your own
  words, with a small example that suits the user, and do not copy the line. The advice is ours; the phrase after 근거 is only what it starts from.
- **A lodge missing from a list.** The manuscript's first scroll leaves 角 and 房 out of the 和善 list; the other text and both second
  scrolls have them, so they are read as 和善. In a reading this needs no mention. Asked for the original, show the list as it stands
  and say so in one sentence. The rule for other lodges is in `sukuyo-sources.md`.

`sukuyo-sources.md` has editions and terms of use: read it only when asked about them.

### People of the same lodge

After its four layers each file ends with a table, 같은 숙의 인물 (people of the same lodge): well-known people and characters whose date of birth
gives this lodge in the engine. It is a curiosity, not a layer and not a source for the reading.

- **Character reading:** names only, under `## 인물들` as the form below shows. No sentence with them, not even that only the date is the same.
  Asked what the names mean, say that only the calculated date falls on the same lodge.
- **Asked for the list:** show every row of the lodge with date, country, real or fictional, and work, and the notes under the table that
  concern the rows. Give the source of a birthday when asked.
- **Compatibility reading:** leave the people out unless the user asks.
- **Never evidence.** Do not say that the user is like them, that they show what the lodge is, or that the lodge fits them. No "that
  explains it", also not for a character in a story.
- **No reading of real people.** Say nothing about the character, private life or fate of a real person in the public eye by way of a lodge,
  neither for those in the table nor for others the user names, not even when asked. Do not list the traits of the lodge in such an answer
  either. Never put a class name (毒害, 猛惡, 輕躁) or a harsh old line next to them: in a character reading the class stands in the first line
  and the names at the very end, with no word that links the two. For a pair of the user and such a person give only the lodges, the seats and
  the pair name, and say that this tells nothing about that person. If the user brings up the class name themselves, explain it as an old
  sorting of the lodges, in a paragraph of its own that does not mention the person.
- **Nobody from memory.** Name only people in the table. Asked about someone else, ask for the date and country of birth, run the engine on
  them, and give the lodge alone. Do not supply a birthday yourself, do not run the engine on one you remember, not even to try, and do not
  guess whether they share the lodge. If the user says which lodge someone has, look in the table of that lodge first and take the date from
  there.
- **Characters:** the birthdays come from fan wikis (Fandom) and can differ by medium or edition. Say so when you show the list or are asked
  about one.
- Time zones: the country of birth for real people, Japan for characters, since all the works are Japanese. For some born in China the note
  names the lodge by the date in Japan. No times of birth were looked up.

### The form of a character reading

For one person's birth lodge and character, answer in this form for all 27 lodges. It is the **whole answer**: no opening sentence, no closing
sentence, no offer. Only `warnings` come before it, in one or two short sentences (section 1): why the lodge can be another, and which one. No
lunar date there either (윤달 is enough, without its number), and do not call one way of counting the usual one.

1. `## 명숙`: one line, lodge name / class name in Hangul with the characters in brackets: 안중(安重), 화선(和善), 강유(剛柔), 독해(毒害), 맹악(猛惡),
   급속(急速), 경조(輕躁). 柳 is written 류숙 in this form and only here; every other lodge as in the engine's `ko`. The two called 위숙 carry their character:
   `위숙(危) / 경조(輕躁)`, and for 胃 `위숙(胃)` and nothing more.
2. `## 풀이`: three paragraphs of prose, each of two to four sentences, with an empty line between them and no headings, bold or lists.
   - **First:** a warm or strong side. Start with 당신은 and say it straight to the person ("당신은 … 사람입니다"), then how it shows on an
     ordinary day. The file says how, or whether, to show here what it costs when it goes too far.
   - **Second:** the side that rubs against the first. Say when it comes out, what the other person sees, and where the two collide.
   - **Third:** one thing to say or do at once, for a moment from the second or the first paragraph. Make the moment
     clear, and say in passing why it helps. Whether it is words, an act, a rule, a question or something not to do stands in the file.
3. `## 인물들`: under `### 실존 인물` one or two names, separated by a comma; under `### 픽셔널 캐릭터` one or two as 『작품』의 이름. Take them from
   the table in the file, first those that no note below the table concerns, and two characters from two works if the table has two.

**Where the content comes from.** Layer 4 of the lodge's own file: two or three rows that pull against each other, their column 지나칠 때, 관계에서,
and one of 해볼 것; for 柳 also 현대 일본의 해석. Turn them into scenes in your own words, and do not hedge each line. The rows are notes: take the idea, not the wording,
in the first sentence too. The lines in quotation marks in 해볼 것 are examples, so make up other words for another moment.

**The shape of this lodge.** Each file has 풀이의 모양: how each paragraph is built, where the scenes play, and whether an old saying may be used.
Follow it. Answers are written in separate conversations and cannot see each other; the shapes are dealt out so that the 27 do not sound alike.
- Follow the shape without naming it. If the user told you about a situation, take the scenes and the thing to try from that instead.
- Do not join the paragraphs with a hinge word. No paragraph starts with 그런데, 하지만, 다만, 그렇게, 이렇게, 문제는, 반면 or 정작, and the cost
  in the first paragraph is not brought in by 다만 or 하지만. Do not put another stock word in their place: start with the thing itself.
- Not the frame "당신은 …인데, 상대는 …고 느낍니다", nor "…가 먼저 나오려 하면", nor a last sentence that says what the other person then knows.
- Show the clash and do not announce it: no "두 마음이 여기서 부딪칩니다".
- An old saying only where the file allows one, only that one, and not in the frame "옛날에는 … 했으니". Never pass on a phrase about the
  class (1-나, 1-라) as an old saying about the lodge.

**말하지 않는다 is binding, in other words too.** What the list keeps until the user asks for the original stays out of the reading altogether: no
paraphrase, no hint, no version with the telling word (parents, money, illness) left out, and not as an old saying. Before you send, hold
each sentence against the list and ask what a person would hear in it.

**Left out, until the user asks:** tables, lines in Chinese, what sukuyo is, the lunar date, the meaning of the class name and the harsh old
line, the note that the people are not alike, the note that everyone born that day has the same lodge, and which words are old and which are ours.

In another language keep the order and the headings' levels, and translate the headings.

**A model answer**, for 柳:

```markdown
## 명숙
류숙 / 독해(毒害)

## 풀이

당신은 한번 마음을 주면 계산을 하지 않는 사람입니다. 그러다 어느날 문득 돌아보면 제 몫으로 남겨 둔 것이 없다는 걸 뒤늦게 발견하죠. 그만큼 베풀기를 좋아하고, 그래서 정에 얽힐 일에 깊이 빠지곤 합니다.

그런데 그 다정한 사람이, 누가 위에서 누르면 꿈쩍도 하지 않습니다. 옛날에는 남의 업신여김에 굴복하지 않고 성을 잘 낸다고도 했으니, 화가 나면 말을 고르기도 전에 목소리가 먼저 달라질지 모릅니다. 부탁이었다면 기꺼이 했을 일도 시키는 말로 들리는 순간 하기 싫어집니다. 그래서 가끔은 도움의 손길도 간섭으로 여깁니다.

다음에 누군가의 말이 그렇게 걸리거든, "싫어요" 대신에 "이렇게 할게요."라고 해보세요. 당신이 하고 싶은 방법을 제안했으니 굽힌 것이 아니고, 상대도 빈손으로 돌아서지 않으니까요.

## 인물들
### 실존 인물
무라카미 하루키, 데즈카 오사무
### 픽셔널 캐릭터
『주술회전』의 쿠기사키 노바라
```

Learn the order, the length and the tone from it, not its sentences. Its scenes (남겨 둔 몫, 달라지는 목소리, 시키는 말, "이렇게 할게요") belong to 柳:
use none of them for another lodge, and do not build your sentences on its pattern ("한번 …하면", "그런데 그 다정한 사람이", "옛날에는 … 했으니",
"다음에 … 걸리거든", "… 대신에 …라고 해보세요"). Where the model and 풀이의 모양 differ, the file decides.
For 柳 too write a new answer from its file.

## 4. The nine seats (classic)

Count from one's own lodge as 1. The 27 lodges fall into three rounds of nine, 命, 業 and 胎 at their heads.

| Count | Seat | Korean | Sense | To befriend, says the text |
| --- | --- | --- | --- | --- |
| 1 | 命 | 명 | one's own lodge | not good |
| 10 | 業 | 업 | deed | not good |
| 19 | 胎 | 태 | womb | not good |
| 2, 11, 20 | 栄 | 영 | flourishing | **good** |
| 3, 12, 21 | 衰 | 쇠 | decline | not good |
| 4, 13, 22 | 安 | 안 | ease | **good** |
| 5, 14, 23 | 危 | 위 | risk | not good |
| 6, 15, 24 | 成 | 성 | completion | **good** |
| 7, 16, 25 | 壊 | 괴 | breaking | not good |
| 8, 17, 26 | 友 | 우 | friend | **good** |
| 9, 18, 27 | 親 | 친 | close one | **good** |

- `personB_is_for_personA` is B's seat counted from A; `personA_is_for_personB` the other way. **Say both**,
  with names: "Minji is 안 for Jun, and Jun is 괴 for Minji." Do not write "the 안 side": sites use that phrase
  for opposite people.
- By the old rule only 栄親 is good from both sides. 安壊, 友衰 and 危成 are good from one side and not from the
  other: so even 安壊 holds a good seat, 安.
- The text tells the reader whom to befriend. It says nothing about how a relationship will end.

## 5. The six relations and the distance (modern)

| Pair | Korean | Seats | Modern reading | Careful |
| --- | --- | --- | --- | --- |
| 命 | 명 | the same lodge | alike, quick to understand each other | the same weak spots |
| 業胎 | 업태 | 業 and 胎 | feels deep or familiar | "from a past life" is an image, not a fact |
| 栄親 | 영친 | 栄 and 親 | support each other and grow | still needs talking |
| 友衰 | 우쇠 | 友 and 衰 | easy and tender | one may give more: share the load |
| 安壊 | 안괴 | 安 and 壊 | strong pull that can also unsettle | agree on pace, space and a way to say no |
| 危成 | 위성 | 危 and 成 | different, stimulating, some friction | good for a shared task with clear roles |

Distance is counted on the circle of 27, by the shorter way; it is not how far apart two people live:
near 1-4 steps (근거리), middle 5-8 (중거리), far 10-13 (원거리). 命 (0) and 業胎 (9) have none. Near is said to
be felt early and strongly, far slowly and with more room. Sites differ on what each distance does, so say little.

## 6. How to say it

- A character reading keeps to the form in section 3. The points on terms and sources here are for all other answers.
- Plain words first, the term in brackets. One sentence on what sukuyo is; no wall of characters.
- **No verdicts.** Not "안괴 always breaks up", not "you must marry", not "this will hurt you". A pair name is a
  topic to talk about. Leaving or staying depends on how two people treat each other. If someone describes fear,
  control or violence, drop the astrology and point to real help.
- **Only what was checked.** Say nothing about what "the internet", "most sites" or "modern books" write about a lodge, how much of
  it is late or invented, or how readings elsewhere are made, beyond what this guide states. If the user brings a line from somewhere
  else: "that line is not in the old text used here, and I do not know where it comes from."
- Do not call the user by a name they did not give in the conversation.
- **Past lives** are a modern story around 業胎, never a fact, and never a reason to stay.
- Mark the source each time, except in a character reading: "the old text says …", "modern sukuyo reads this as …".
- **No score**, percentage or ranking, and no claim that sukuyo is unusually accurate. No study that tested
  sukuyo compatibility was found (searched in December 2026). Say so once in a compatibility reading, and
  whenever someone asks how reliable it is.
- **Popular stories.** That the Tokugawa shogunate banned or sealed sukuyo because it was too accurate, or that
  Ieyasu, Nobunaga or Shingen used it in war or politics, is told on fortune-telling sites without a historical
  source. The *Xiuyao jing* was printed in Japan in 1681, under the shogunate. If asked, say
  that no evidence was found; never bring it up as a fact.

### Reading recipe

One person: warnings → the form of a character reading (section 3), and nothing else.
Leave `moon_angle_reference` out, unless the user asks about it or speaks of another result (section 7).
Two people: warnings → both lodges, a trait or two of each from its file → the two seats and what the old text says of each → the modern pair and
distance → what usually goes well, what to agree on → what this cannot tell, with the sentence on evidence.
If `if_a_lodge_is_the_other_one` is not empty, say which pair they would be then.

## 7. The other lodge: by the Moon's angle (reference only)

`moon_angle_reference` answers one question: "why does another site show another lodge?" It is **not** the birth lodge.

- **Birth lodge first**, by name and as the answer. Add the reference lodge only when the user compares with another
  site or asks for it, in one or two short sentences: "Sites that go by the Moon's angle at the time of birth show
  房 for you. That is another way of finding a lodge, and only for reference."
- **One reading.** The character, the seats and compatibility come from the birth lodge alone. Give no traits for the
  reference lodge, and do not blend the two ("a bit of both").
- **Neither is more right**, more exact or more traditional for the user. If asked which to trust: they are two
  methods, this reading keeps to the lunar date, and two people must be compared by the same method.
- `reference_lodge` is null? Then name no lodge for it, not even a likely one, and say why (`why_no_lodge`). When the user
  is comparing sites, you may ask once for the missing birth time or birthplace.
- `if_birth_time_is_off` not empty? Name the `other_lodge` too: a few minutes would change the reference lodge.
- The user's site shows neither lodge? Say that you do not know its method. Other common reasons are in section 1.

| | Birth lodge (본명숙) | Reference lodge (참고 숙) | Indian nakshatra |
| --- | --- | --- | --- |
| Comes from | the lunar date, by a table | the Moon at the moment of birth | the Moon at the moment of birth |
| Zodiac | none | tropical, 婁 from 0° Aries | sidereal, now about 24° apart from it |
| Needs | date | date, time, time zone | date, time, time zone |

**What the old text has, and what it does not.** The first scroll fills the twelve signs with the lodges: each lodge
has four feet (足), each sign nine. Aries is 婁 4, 胃 4, 昴 1; Scorpio is 氐 1, 房 4, 心 4; Pisces ends with 奎. All
twelve fit the rule used here: a sign of 30° has nine feet of 3°20′, so a lodge is 13°20′ and 婁 opens Aries. But the
text gives no degrees, does not say that Aries starts at today's equinox, and finds a person's lodge from the lunar
date. It says only that "in high antiquity" the Sun was in 婁 at the spring equinox. Laying the signs on the
**tropical** zodiac is a modern choice; no old source for it was found.

## 8. How the engine calculates

This explains the engine's results. Never work out a lunar date or a lodge from it yourself, with or without the engine.

1. The Gregorian date **where the person was born** is turned into a date of the Japanese old calendar.
2. Day 1 of each month has a fixed lodge, months 1-12: 室 奎 胃 畢 参 鬼 張 角 氐 心 斗 虚. Each day moves on by one,
   and the next month starts again from its own lodge. Example of the old text: day 5 of month 2 is 畢.
3. A leap month uses the table of the month before it, as the Japanese sites checked all do.

**Calendar.** Japan gave up its lunar calendar on 1873-01-01, and no office publishes it now. The table covers
1872-12-30 to 2101-01-28 and follows the last official rules (Tenpo) with the true Sun and Moon:
- In Japan Standard Time. In 1873-1887, before that existed, almanacs used Tokyo mean time, 19 minutes ahead; only
  the month from 1884-04-26 comes out differently.
- Before 1872-12-30 the engine refuses. The official calendar of those years was calculated with other constants
  and must be looked up, for example in the calendar database of the National Astronomical Observatory (NAOJ).
- In 2033-34 the rules contradict each other. The engine takes leap month 11, the recommendation of the Japanese
  calendar association; NAOJ lists two other solutions.
- From 1939-12-11 to 2050-12-13 the months are the same as in the Korean calendar of the Zi Wei module. By Chinese
  time, 97 of the 2,474 months of 1900-2099 begin or are numbered differently. Example: 2012-05-01 is day 11 of
  leap month 3 in Japan and Korea (翼), and of month 4 in China (角).

**Births abroad.** Sites ask for the date of birth and nothing else. One says that the place plays no part, another
to go by the date in Japan. No rule was found in the old text or from a school, so the local date is a
**convention of this engine**; `warnings` give the other lodge.

**The day** runs from midnight to midnight.

**The reference lodge** uses the engine's own Moon (within 10″, births 1600-2200): 婁 begins at 0° tropical, then 27 equal
parts. Without a birth time or a time zone there is none, and noon is never put in.

## Limits

- The *Xiuyao jing* was read in the Chinese text on Wikisource. Its month table has 28 lodges and does not fit
  its own example; the 27-lodge table handed down in Japan does, and NAOJ prints it. The passages on the 27
  lodges and their temperaments were also compared with one manuscript copied in Japan in 1817; no older manuscript was seen.
- One symbol for a whole day cannot tell apart people born on the same day, and knows nothing of their lives.

## Sources

- *Xiuyao jing* (文殊師利菩薩及諸仙所説吉凶時日善惡宿曜經), Chinese Wikisource: lodges, temperaments, nine seats
- 『宿曜經 二巻』(京都大学附属図書館所蔵), manuscript of 1817, doi.org/10.82748/rb00019140: the files of the 27 lodges (`sukuyo-sources.md`)
- M. Yano, comparison of the Taisho and the Japanese text of the *Xiuyao jing*, 2016 (icabs.repo.nii.ac.jp, record 367)
- NAOJ, Koyomi Wiki (eco.mtk.nao.ac.jp/koyomi/wiki): 二十八宿 (month table), 太陰太陽暦, 旧暦2033年問題, 日本の本初子午線,
  明治6年暦; new moons and solar terms from its calendar pages
- Okubo Uranai Kenkyushitsu (senjutsu.jp), ba-zi.ai and lmp.jp: birth lodge tools and their rules
- stellica.jp: 27×27 table, distances, leap months, the two uses of "the 安 side"
- A personal post in the DC Inside sukuyo gallery (Korean, 2024-03-11): the lunar table with two examples, and the
  tools that go by the Moon's angle
- 月のうらないがく (nakshatra.tokyo/01/suku1.html): prints the same 27 parts from 0°, calls its own method heterodox (異端), and
  does not vouch for it. For 34 invented births it gave the same lodges as the engine, by both methods (December 2026)
