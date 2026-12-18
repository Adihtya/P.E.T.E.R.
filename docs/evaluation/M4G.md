# M4G · Synthetic speech results

CPU, multilingual Base, whisper.cpp 1.9.6. Each CLI invocation reloads the model.
Latency includes WAV encoding and CLI startup, excluding voice generation and preflight.
Exact matches ignore punctuation and case. Script differences count as errors.
Five synthetic examples per group cannot estimate personal accuracy.

## English · Samantha · en

| Reference | Transcript | Edits | ms |
|---|---|---:|---:|
| Hello Peter, open the calendar. | Hello Peter, open the calendar. | 0 | 988 |
| What time is it now? | What time is it now? | 0 | 984 |
| Please remember my favorite color is blue. | Please remember my favorite color is blue. | 0 | 947 |
| Show me my notes for today. | Show me my notes for today. | 0 | 927 |
| Stop talking now. | Stop talking now. | 0 | 903 |

5/5 exact, 0/26 word edits (0.0% WER), median 947 ms.

## Hindi · Lekha · hi

| Reference | Transcript | Edits | ms |
|---|---|---:|---:|
| नमस्ते पीटर आज कौन सा दिन है | Namaste Peter, Today is a very good day. | 8 | 988 |
| अभी कितने बजे हैं | ابھی kitne bhajhi hai. | 4 | 984 |
| मेरा नाम आदित्य है | میرا Nam Aditya He | 4 | 1004 |
| मुझे कल सुबह याद दिलाना | مجھیکل سبہ یاد دیلانا | 5 | 1113 |
| कृपया बोलना बंद करो | پریپیا بولنا بند کرو | 4 | 1061 |

0/5 exact, 25/24 word edits (104.2% WER), median 1004 ms.

## Hinglish · Lekha · auto

| Reference | Transcript | Edits | ms |
|---|---|---:|---:|
| Peter मेरा calendar खोलो | பیٹھر میرا کالیندر کھولو | 4 | 1746 |
| आज की meeting कब है | Today's meeting is when? | 4 | 1746 |
| मेरे notes दिखाओ | Mere note di kau. | 4 | 1704 |
| मुझे एक reminder लगाना है | مجھی یک ریمیندر لگانا ہے | 5 | 1861 |
| music बंद करो | NEWSYC BAND CARO | 3 | 1879 |

0/5 exact, 20/20 word edits (100.0% WER), median 1746 ms.

macOS child-process peak RSS including voice tools: 377.4 MiB.
