# Target machine

Owner-specified MacBook Air M5, 16 GB unified memory, 512 GB SSD, macOS. Baseline Python 3.14.7. Measure process memory and system pressure separately. For future voice tests record cold startup, warm median and p95 time to first sound, thermal behavior and battery impact over 30 minutes. No voice measurements yet.

M2F on Python 3.14.7 measured 18,235,392 bytes peak process RSS for 100,000 synthetic greeting turns. This includes Python. No hardware audio, sustained thermal or model memory tests were run.

M4I CPU benchmark on macOS measured peak recognizer child RSS of 378.8 MiB for Base and 857.1 MiB for Small. This excludes parent and synthesis tools. Median fresh phrase latency ranged from 1.311 to 2.550 seconds for Base and 4.202 to 8.594 seconds for Small. Each call reloads weights. No GPU, sustained thermal or battery measurements.
