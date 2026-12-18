# M4H · Hindi and Hinglish prompt comparison

Whisper Base CPU, whisper.cpp 1.9.6, one synthetic Lekha voice. Each phrase uses the same audio for all settings. Times include model reload. Script differences count as word errors. No transliteration or semantic scoring.

Fixed prompt — नमस्कार। हम हिंदी में बात कर रहे हैं। English words भी इस्तेमाल होते हैं।

Selection minimizes development edits, then favors exact matches and lower median time. Only compare the selected setting and M4G baseline on fresh phrases. These samples cannot establish real speaker accuracy.

## Hindi

### Development

| Setting | Edits / words | WER | Exact | Median ms |
|---|---:|---:|---:|---:|
| hi | 25/24 | 104.2% | 0/5 | 1050 |
| hi + prompt | 14/24 | 58.3% | 0/5 | 1278 |
| auto | 25/24 | 104.2% | 0/5 | 1761 |
| auto + prompt | 14/24 | 58.3% | 0/5 | 2007 |

| Reference | Setting | Transcript | Edits | ms |
|---|---|---|---:|---:|
| नमस्ते पीटर आज कौन सा दिन है | hi | Namaste Peter, Today is a very good day. | 8 | 1072 |
| अभी कितने बजे हैं | hi | ابھی kitne bhajhi hai. | 4 | 945 |
| मेरा नाम आदित्य है | hi | میرا Nam Aditya He | 4 | 1009 |
| मुझे कल सुबह याद दिलाना | hi | مجھیکل سبہ یاد دیلانا | 5 | 1126 |
| कृपया बोलना बंद करो | hi | پریپیا بولنا بند کرو | 4 | 1050 |
| नमस्ते पीटर आज कौन सा दिन है | hi + prompt | नमस्ते पीतर आज कोन सा दिन है | 2 | 1342 |
| अभी कितने बजे हैं | hi + prompt | अपी कितने बचे हैं | 2 | 1144 |
| मेरा नाम आदित्य है | hi + prompt | मेरनाम आदिते है | 3 | 1161 |
| मुझे कल सुबह याद दिलाना | hi + prompt | मुजी कल सुबह्याद दिलाना | 3 | 1322 |
| कृपया बोलना बंद करो | hi + prompt | आग्या बूलना बन्कर। | 4 | 1278 |
| नमस्ते पीटर आज कौन सा दिन है | auto | Namaste Peter, Today is a very good day. | 8 | 1718 |
| अभी कितने बजे हैं | auto | ابھی kitne bhajhi hai. | 4 | 1668 |
| मेरा नाम आदित्य है | auto | میرا Nam Aditya He | 4 | 1761 |
| मुझे कल सुबह याद दिलाना | auto | مجھیکل سبہ یاد دیلانا | 5 | 1976 |
| कृपया बोलना बंद करो | auto | Крипя больно банкару. | 4 | 1863 |
| नमस्ते पीटर आज कौन सा दिन है | auto + prompt | नमस्ते पीतर आज कोन सा दिन है | 2 | 2105 |
| अभी कितने बजे हैं | auto + prompt | अपी कितने बचे हैं | 2 | 1820 |
| मेरा नाम आदित्य है | auto + prompt | मेरनाम आदिते है | 3 | 1915 |
| मुझे कल सुबह याद दिलाना | auto + prompt | मुजी कल सुबह्याद दिलाना | 3 | 2007 |
| कृपया बोलना बंद करो | auto + prompt | Крепя бульна бандкару | 4 | 2023 |

Selected **hi + prompt**. Baseline **hi**.

### Held out

| Setting | Edits / words | WER | Exact | Median ms |
|---|---:|---:|---:|---:|
| hi | 26/25 | 104.0% | 0/5 | 1352 |
| hi + prompt | 16/25 | 64.0% | 0/5 | 1431 |

| Reference | Setting | Transcript | Edits | ms |
|---|---|---|---:|---:|
| आज मौसम कैसा है | hi | آج موسم کے سا ہے | 5 | 1480 |
| मुझे पानी पीने की याद दिलाओ | hi | مجھے پانی پینے کی یاد دلاو | 6 | 1236 |
| मेरी अगली छुट्टी कब है | hi | میری اگلی چھوٹی کب ہے | 5 | 1132 |
| आवाज़ थोड़ी कम कर दो | hi | ابwaas forikam kadu | 5 | 2239 |
| कल रात कितनी बारिश हुई | hi | سکل رات کتنی بارش ہوئی | 5 | 1352 |
| आज मौसम कैसा है | hi + prompt | अज मस्म के साहे | 4 | 1302 |
| मुझे पानी पीने की याद दिलाओ | hi + prompt | मुजी पानी भीने की याद दिला। | 3 | 1431 |
| मेरी अगली छुट्टी कब है | hi + prompt | मेरी धली जोती कब है | 2 | 1320 |
| आवाज़ थोड़ी कम कर दो | hi + prompt | आवास्वोरी कम कर। | 3 | 1465 |
| कल रात कितनी बारिश हुई | hi + prompt | अगल्रात कितनी बारिच होी | 4 | 1499 |

## Hinglish

### Development

| Setting | Edits / words | WER | Exact | Median ms |
|---|---:|---:|---:|---:|
| hi | 19/20 | 95.0% | 0/5 | 1183 |
| hi + prompt | 15/20 | 75.0% | 0/5 | 1273 |
| auto | 20/20 | 100.0% | 0/5 | 1992 |
| auto + prompt | 15/20 | 75.0% | 0/5 | 2169 |

| Reference | Setting | Transcript | Edits | ms |
|---|---|---|---:|---:|
| Peter मेरा calendar खोलो | hi | பیٹھر میرا کالیندر کھولو | 4 | 1183 |
| आज की meeting कब है | hi | Today's meeting is when? | 4 | 1009 |
| मेरे notes दिखाओ | hi | میری نور்டிக் காவ | 3 | 1290 |
| मुझे एक reminder लगाना है | hi | مجھی یک ریمیندر لگانا ہے | 5 | 1109 |
| music बंद करो | hi | NEWSYC BAND CARO | 3 | 1467 |
| Peter मेरा calendar खोलो | hi + prompt | पीजर मेरा कालिंदर कोलो | 3 | 1430 |
| आज की meeting कब है | hi + prompt | अज की मीतन कब हैं। | 3 | 1272 |
| मेरे notes दिखाओ | hi + prompt | मेरे इस्दिका। | 2 | 1273 |
| मुझे एक reminder लगाना है | hi + prompt | मुजी क्रिमानदर नगाना है | 4 | 1486 |
| music बंद करो | hi + prompt | NUSIK BAND KARU | 3 | 1228 |
| Peter मेरा calendar खोलो | auto | பیٹھر میرا کالیندر کھولو | 4 | 1992 |
| आज की meeting कब है | auto | Today's meeting is when? | 4 | 1835 |
| मेरे notes दिखाओ | auto | Mere note di kau. | 4 | 1831 |
| मुझे एक reminder लगाना है | auto | مجھی یک ریمیندر لگانا ہے | 5 | 2204 |
| music बंद करो | auto | NEWSYC BAND CARO | 3 | 2096 |
| Peter मेरा calendar खोलो | auto + prompt | पीजर मेरा कालिंदर कोलो | 3 | 2275 |
| आज की meeting कब है | auto + prompt | अज की मीतन कब हैं। | 3 | 2179 |
| मेरे notes दिखाओ | auto + prompt | मेरे इस्ते का। | 2 | 2030 |
| मुझे एक reminder लगाना है | auto + prompt | मुजी क्रिमानदर नगाना है | 4 | 2169 |
| music बंद करो | auto + prompt | NUSIK BAND KARU | 3 | 2021 |

Selected **hi + prompt**. Baseline **auto**.

### Held out

| Setting | Edits / words | WER | Exact | Median ms |
|---|---:|---:|---:|---:|
| auto | 21/21 | 100.0% | 0/5 | 1929 |
| hi + prompt | 23/21 | 109.5% | 0/5 | 1418 |

| Reference | Setting | Transcript | Edits | ms |
|---|---|---|---:|---:|
| मेरी email पढ़ो | auto | میری ایمیل پڑھو | 3 | 1929 |
| दस मिनट का timer लगाओ | auto | 10 minutes' timer' lago | 4 | 1941 |
| इस file का नाम बदलो | auto | is file called NAMBADLO. | 4 | 1833 |
| आज का schedule बताओ | auto | آج کا شیدیول بتاؤ | 4 | 1893 |
| नया project शुरू करें | auto | نہ ya pr wayag churu kare | 6 | 2142 |
| मेरी email पढ़ो | hi + prompt | मेरी इ में पर हो | 4 | 1234 |
| दस मिनट का timer लगाओ | hi + prompt | 10-10 मिनत का तामर नगा। | 5 | 1418 |
| इस file का नाम बदलो | hi + prompt | Is file ka nam badlo? | 4 | 1115 |
| आज का schedule बताओ | hi + prompt | अज का अज का अचे गूल बदा। | 6 | 1531 |
| नया project शुरू करें | hi + prompt | रहे हैं। | 4 | 1444 |
