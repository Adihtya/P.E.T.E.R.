# M4I · Multilingual Base and Small on macOS

CPU whisper.cpp 1.9.6, no script prompt. Both models receive identical PCM. Each pair runs sequentially, alternating the first model. Timing includes CLI launch and model reload, excluding synthesis, worker transfer and checksum checks. WER counts script changes. Exact matches ignore punctuation and case. These synthetic voices cannot predict accuracy on personal speech. Invalid UTF-8 or empty output counts as a full deletion and is marked no usable text.

## Regression

### English · Samantha · en

| Setting | Edits / words | WER | Exact | Median ms |
|---|---:|---:|---:|---:|
| base | 0/26 | 0.0% | 5/5 | 1047 |
| small | 0/26 | 0.0% | 5/5 | 3045 |

| Reference | Setting | Transcript | Edits | ms |
|---|---|---|---:|---:|
| Hello Peter, open the calendar. | base | Hello Peter, open the calendar. | 0 | 1009 |
| What time is it now? | base | What time is it now? | 0 | 1047 |
| Please remember my favorite color is blue. | base | Please remember my favorite color is blue. | 0 | 1020 |
| Show me my notes for today. | base | Show me my notes for today. | 0 | 1095 |
| Stop talking now. | base | Stop talking now. | 0 | 1342 |
| Hello Peter, open the calendar. | small | Hello Peter, open the calendar. | 0 | 2877 |
| What time is it now? | small | What time is it now? | 0 | 2839 |
| Please remember my favorite color is blue. | small | Please remember my favorite color is blue. | 0 | 3050 |
| Show me my notes for today. | small | Show me my notes for today. | 0 | 3045 |
| Stop talking now. | small | Stop talking now. | 0 | 3170 |

### Hindi · Lekha · hi

| Setting | Edits / words | WER | Exact | Median ms |
|---|---:|---:|---:|---:|
| base | 25/24 | 104.2% | 0/5 | 1218 |
| small | 12/24 | 50.0% | 0/5 | 4466 |

| Reference | Setting | Transcript | Edits | ms |
|---|---|---|---:|---:|
| नमस्ते पीटर आज कौन सा दिन है | base | Namaste Peter, Today is a very good day. | 8 | 1162 |
| अभी कितने बजे हैं | base | ابھی kitne bhajhi hai. | 4 | 1218 |
| मेरा नाम आदित्य है | base | میرا Nam Aditya He | 4 | 1132 |
| मुझे कल सुबह याद दिलाना | base | مجھیکل سبہ یاد دیلانا | 5 | 1548 |
| कृपया बोलना बंद करो | base | پریپیا بولنا بند کرو | 4 | 1391 |
| नमस्ते पीटर आज कौन सा दिन है | small | नमस्ती पीटर आज कोंसा दिन है | 3 | 4360 |
| अभी कितने बजे हैं | small | अभी कितने बजे है? | 1 | 3754 |
| मेरा नाम आदित्य है | small | मिरा नाम आदिट्ते है | 2 | 4700 |
| मुझे कल सुबह याद दिलाना | small | मुझी कल सुभेयात दिलाना | 3 | 4466 |
| कृपया बोलना बंद करो | small | अग्रित्या बुल्ना बन्द करो | 3 | 5587 |

### Hinglish · Lekha · auto

| Setting | Edits / words | WER | Exact | Median ms |
|---|---:|---:|---:|---:|
| base | 20/20 | 100.0% | 0/5 | 2574 |
| small | 11/20 | 55.0% | 0/5 | 7980 |

| Reference | Setting | Transcript | Edits | ms |
|---|---|---|---:|---:|
| Peter मेरा calendar खोलो | base | பیٹھر میرا کالیندر کھولو | 4 | 2383 |
| आज की meeting कब है | base | Today's meeting is when? | 4 | 2574 |
| मेरे notes दिखाओ | base | Mere note di kau. | 4 | 2419 |
| मुझे एक reminder लगाना है | base | مجھی یک ریمیندر لگانا ہے | 5 | 2698 |
| music बंद करो | base | NEWSYC BAND CARO | 3 | 2779 |
| Peter मेरा calendar खोलो | small | पीटर मेरा कालिन्दर खोलो | 2 | 7980 |
| आज की meeting कब है | small | अज की मीटिंक कब है? | 2 | 7665 |
| मेरे notes दिखाओ | small | Miri notes the cow. | 3 | 7000 |
| मुझे एक reminder लगाना है | small | मुझी एक रिमाइंदर लगाना है. | 2 | 8814 |
| music बंद करो | small | मुजिक बंट करो | 2 | 8001 |

## Fresh

### English · Samantha · en

| Setting | Edits / words | WER | Exact | Median ms |
|---|---:|---:|---:|---:|
| base | 1/26 | 3.8% | 4/5 | 1311 |
| small | 1/26 | 3.8% | 4/5 | 4202 |

| Reference | Setting | Transcript | Edits | ms |
|---|---|---|---:|---:|
| Please switch off the lights | base | Please switch off the lights. | 0 | 1245 |
| Read the next page aloud | base | Read the next page aloud. | 0 | 1379 |
| How far is the nearest station | base | How far is the nearest station? | 0 | 1298 |
| Start a new conversation | base | Start a new conversation. | 0 | 1370 |
| Set an alarm for seven tomorrow | base | Set an alarm for 7 tomorrow. | 1 | 1311 |
| Please switch off the lights | small | Please switch off the lights. | 0 | 4004 |
| Read the next page aloud | small | Read the next page aloud. | 0 | 4376 |
| How far is the nearest station | small | How far is the nearest station? | 0 | 4209 |
| Start a new conversation | small | Start a new conversation. | 0 | 3720 |
| Set an alarm for seven tomorrow | small | Set an alarm for 7 tomorrow. | 1 | 4202 |

### Hindi · Lekha · hi

| Setting | Edits / words | WER | Exact | Median ms |
|---|---:|---:|---:|---:|
| base | 24/23 | 104.3% | 0/5 | 1480 |
| small | 8/23 | 34.8% | 1/5 | 5277 |

| Reference | Setting | Transcript | Edits | ms |
|---|---|---|---:|---:|
| मुझे एक कहानी सुनाओ | base | مجھے ایک کہانی سناو | 4 | 1451 |
| आज बाहर कितनी गर्मी है | base | آج بہر کتنیگر میں ہے | 5 | 1705 |
| किताब का पहला पन्ना पढ़ो | base | کی طرف کا پہلا پنا پڑھو. | 6 | 1630 |
| शाम को दूध लाना है | base | شام کو دود لانا ہے | 5 | 1401 |
| अगली ट्रेन कब आएगी | base | — no usable text — | 4 | 1480 |
| मुझे एक कहानी सुनाओ | small | मुजी एक कहानी सूनाव | 2 | 5277 |
| आज बाहर कितनी गर्मी है | small | आज बाहर कितनी गर्मी है | 0 | 5255 |
| किताब का पहला पन्ना पढ़ो | small | अदियाड़ा किताब का पहला पना पड़ो। | 3 | 5821 |
| शाम को दूध लाना है | small | शाम को दूद लाना है. | 1 | 4645 |
| अगली ट्रेन कब आएगी | small | अग्ली ट्रेंट कब आएगी | 2 | 5289 |

### Hinglish · Lekha · auto

| Setting | Edits / words | WER | Exact | Median ms |
|---|---:|---:|---:|---:|
| base | 19/23 | 82.6% | 0/5 | 2550 |
| small | 12/23 | 52.2% | 0/5 | 8594 |

| Reference | Setting | Transcript | Edits | ms |
|---|---|---|---:|---:|
| मेरी playlist चालू करो | base | میری پلیلس چالو کرو | 4 | 2439 |
| इस message को पढ़ो | base | اس message ko parho | 3 | 2550 |
| आज का weather कैसा है | base | Today's weather is so good. | 5 | 2548 |
| एक नया folder बनाओ | base | اي نياس أولدر بناؤ | 4 | 4941 |
| कल की flight कितने बजे है | base | बाचिकल की व्लाग कितने बचि है? | 3 | 2950 |
| मेरी playlist चालू करो | small | मेरी प्लेलिस्त चालो करो | 2 | 8629 |
| इस message को पढ़ो | small | इस मैसच को पर हो. | 3 | 7829 |
| आज का weather कैसा है | small | आजका वेदर कैसा है | 3 | 8205 |
| एक नया folder बनाओ | small | एक नया सुल्टर बनाओ. | 1 | 8594 |
| कल की flight कितने बजे है | small | अगर कि प्लाएक कितने बजे है | 3 | 8980 |

## Peak recognizer RSS

- base — 378.8 MiB
- small — 857.1 MiB

Each worker launches only its assigned recognizer. macOS child RSS excludes the Python parent and synthetic voice generation.
