॰ ============================================================================
॰ प्रवाह (Pravaha) — End-to-End Node.js-Alternative Backend Demo (main_demo.sas)
॰ Exercises:
॰   - Boot Event Loop + Microtask Queue + Timers + Express-style HTTP Router
॰   - Enqueue initial microtask (runs BEFORE any macrotask!)
॰   - Schedule 2 async timers (tick 2 & tick 5)
॰   - Enqueue 6 HTTP requests:
॰       #1 GET /
॰       #2 GET /api/fib (computes F(10)=55 live + spawns async microtask!)
॰       #3 GET /api/admin (no token -> 401 Unauthorized via Auth Middleware!)
॰       #4 GET /api/admin (token=108 -> 200 OK Authorized!)
॰       #5 GET /unknown   (-> 404 Not Found!)
॰       #6 GET /health    (-> 200 OK with live ticks & total_reqs!)
॰   - Drain Event Loop + Print Final Telemetry Summary
॰ ============================================================================

उपरिभारः क्षणिक०म् ०षोड्१००००न ।
स्थानसापेक्षयोगः स्तूपसूचकःम् स्तूपतलम्ॱउपरिन ।
योगः स्तूपसूचकःम् स्तूपसूचकःन स्तूपतलम्ॱअधःन ।
लङ्घनम् पुनःस्थानम्म् प्रवाहआरम्भःय् ।

स्थानसापेक्षयोगः अर्थ०म् प्रवाहशीर्षकम्ॱउपरिन ।
योगः अर्थ०म् अर्थ०न प्रवाहशीर्षकम्ॱअधःन ।
लङ्घनम् पुनःस्थानम्म् मुद्रणपाठःय् ।

॰ 1. queueMicrotask(id=1, val=100) — must fire BEFORE Tick 1 HTTP requests!
योगः अर्थ०म् शून्यःन १न ।
योगः अर्थ१म् शून्यःन १००न ।
लङ्घनम् पुनःस्थानम्म् सूक्ष्मकार्ययोजनम्य् ।

॰ 2. setTimeout(timer_id=1, tick=2) & setTimeout(timer_id=2, tick=5)
योगः अर्थ०म् शून्यःन १न ।
योगः अर्थ१म् शून्यःन २न ।
लङ्घनम् पुनःस्थानम्म् कालयोजनम्य् ।
योगः अर्थ०म् शून्यःन २न ।
योगः अर्थ१म् शून्यःन ५न ।
लङ्घनम् पुनःस्थानम्म् कालयोजनम्य् ।

॰ 3. Enqueue 6 HTTP requests into the non-blocking macrotask queue
योगः अर्थ०म् शून्यःन १न ।   ॰ GET /
योगः अर्थ१म् शून्यःन ०न ।
योगः अर्थ२म् शून्यःन १न ।
लङ्घनम् पुनःस्थानम्म् निवेदनयोजनम्य् ।

योगः अर्थ०म् शून्यःन ३न ।   ॰ GET /api/fib (spawns post-response microtask!)
योगः अर्थ१म् शून्यःन ०न ।
योगः अर्थ२म् शून्यःन २न ।
लङ्घनम् पुनःस्थानम्म् निवेदनयोजनम्य् ।

योगः अर्थ०म् शून्यःन ४न ।   ॰ GET /api/admin (no token -> 401!)
योगः अर्थ१म् शून्यःन ०न ।
योगः अर्थ२म् शून्यःन ३न ।
लङ्घनम् पुनःस्थानम्म् निवेदनयोजनम्य् ।

योगः अर्थ०म् शून्यःन ४न ।   ॰ GET /api/admin (token=108 -> 200!)
योगः अर्थ१म् शून्यःन १०८न ।
योगः अर्थ२म् शून्यःन ४न ।
लङ्घनम् पुनःस्थानम्म् निवेदनयोजनम्य् ।

योगः अर्थ०म् शून्यःन ९न ।   ॰ GET /unknown -> 404!
योगः अर्थ१म् शून्यःन ०न ।
योगः अर्थ२म् शून्यःन ५न ।
लङ्घनम् पुनःस्थानम्म् निवेदनयोजनम्य् ।

योगः अर्थ०म् शून्यःन २न ।   ॰ GET /health -> live telemetry!
योगः अर्थ१म् शून्यःन ०न ।
योगः अर्थ२म् शून्यःन ६न ।
लङ्घनम् पुनःस्थानम्म् निवेदनयोजनम्य् ।

॰ 4. Run Event Loop until all queues & timers drain!
लङ्घनम् पुनःस्थानम्म् घटनाचक्रम्य् ।

॰ 5. Print Telemetry Summary
लङ्घनम् पुनःस्थानम्म् प्रवाहसारांशःय् ।

॰ Clean bare-metal exit (0x5555 -> 0x100000)
उपरिभारः क्षणिक४म् ०षोड्१००न ।
उपरिभारः क्षणिक५म् ०षोड्५न ।
योगः क्षणिक५म् क्षणिक५न ०षोड्५५५न ।
निधानम्ॱअ३२ क्षणिक४य् ०न क्षणिक५न ।

समाप्तिचक्रम्ॱॱ
लङ्घनम् शून्यःम् समाप्तिचक्रम्य् ।
