# प्रवाह (Pravaha) v0.6 — Sassembly v1.2.2 (.t1)
# HTTP/1.1 keep-alive demo server (one loopback client per run), KoshaDB file bridge,
# logical-clock token bucket, circuit breaker, request-signed auth, recorded replay.
# Build outputs (build/) are generated from src/ and are not committed.

# The built-in server (src/sevaka.t1) is an application on the framework (src/lipi.t1, src/seva.t1)
LIB_SRCS := src/sha256.t1 src/sha1.t1 src/kosha_bridge.t1 src/resilience.t1 src/otel.t1 src/lipi.t1 src/sankocha.t1 src/vistara.t1 src/vastupathana.t1 src/pramanapatra.t1 src/dvaya.t1 src/bahukhanda.t1 src/satrakosha.t1 src/svikriti.t1 src/seva.t1 src/sevaka.t1
T1_SRCS  := $(LIB_SRCS) src/pravaha.t1
T1_ELF   := build/pravaha_t1.elf
TCP_SRCS := $(LIB_SRCS) src/pravaha_tcp.t1
TCP_ELF  := build/pravaha_tcp.elf
DATA_DIR := data
PORT     ?= 8080
# Instruction budget for the emulated server; it halts when this is spent.
STEPS    ?= 1000000000
# Serving, replaying and testing run natively by default, with no emulator. That needs a sassembly-run
# that takes the socket flags (--record-events LOG --listen ADDR, and --events LOG), as v1.2.2's does;
# point SASSEMBLY_RUN at one if the one on PATH is older. NATIVE=0 uses the yantra-run emulator instead.
NATIVE        ?= 1
SASSEMBLY_RUN ?= $(or $(PRAVAHA_NATIVE_RUN),sassembly-run)
ifeq ($(NATIVE),1)
LIVE   = YANTRA_STEPS=$(STEPS) YANTRA_FILES=$(PWD)/$(DATA_DIR) $(SASSEMBLY_RUN)
REPLAY = YANTRA_STEPS=$(STEPS) YANTRA_FILES=$(PWD)/$(DATA_DIR) $(SASSEMBLY_RUN)
else
LIVE   = YANTRA_STEPS=$(STEPS) yantra-run --files $(PWD)/$(DATA_DIR)
REPLAY = YANTRA_STEPS=$(STEPS) yantra-run --files $(PWD)/$(DATA_DIR)
endif

# Framework (प्रवाहसेवा): what an application links against
FW_SRCS  := src/sha256.t1 src/sha1.t1 src/lipi.t1 src/sankocha.t1 src/vistara.t1 src/vastupathana.t1 src/pramanapatra.t1 src/dvaya.t1 src/bahukhanda.t1 src/satrakosha.t1 src/svikriti.t1 src/seva.t1
APP      ?= examples/namaste.t1
APP_ELF  := build/$(basename $(notdir $(APP))).elf

# Legacy T0 (.sas) modules
T0_SRCS  := src/main.sas src/io.sas src/event_loop.sas src/router.sas src/parser.sas src/data_layout.sas
T0_FULL  := build/pravaha_full.sas
T0_ELF   := build/pravaha.elf

.PHONY: all build run cli serve replay reset test gen-check bench build-t0 run-t0 app app-build app-t0 clean

all: build

build: $(T1_ELF) $(TCP_ELF) build/namaste.elf

# An application is the framework plus one app module whose entry is मुख्यम्.
# The module name is read from the app's first line (मण्डलम् <name> ॥).
build/%.elf: examples/%.t1 $(FW_SRCS)
	@mkdir -p build
	sassembly-build --entry "$$(sed -n '1s/^मण्डलम् \(.*\) ॥.*/\1/p' $<)" मुख्यम् -o $@ $(FW_SRCS) $<

app-build:
	@mkdir -p build
	sassembly-build --entry "$$(sed -n '1s/^मण्डलम् \(.*\) ॥.*/\1/p' $(APP))" मुख्यम् -o $(APP_ELF) $(FW_SRCS) $(APP)

# Build and serve your own application:  make app APP=path/to/app.t1 PORT=8080
app: app-build
	@mkdir -p $(DATA_DIR)
	@echo "$(APP) listening on http://127.0.0.1:$(PORT) (one client, then exit)..."
	$(LIVE) --record-events $(DATA_DIR)/app.log --listen 127.0.0.1:$(PORT) $(APP_ELF)

$(T1_ELF): $(T1_SRCS)
	@mkdir -p build
	sassembly-build --entry प्रवाहः मुख्यम् -o $(T1_ELF) $(T1_SRCS)

$(TCP_ELF): $(TCP_SRCS)
	@mkdir -p build
	sassembly-build --entry प्रवाहजालम् मुख्यम् -o $(TCP_ELF) $(TCP_SRCS)

run: $(T1_ELF)
	@mkdir -p $(DATA_DIR)
	YANTRA_STEPS=10000000 YANTRA_FILES=$(PWD)/$(DATA_DIR) sassembly-run $(T1_ELF)

cli: $(T1_ELF)
	@mkdir -p $(DATA_DIR)
	YANTRA_STEPS=10000000 YANTRA_FILES=$(PWD)/$(DATA_DIR) sassembly-run $(T1_ELF) $(ARGS)

serve: $(TCP_ELF)
	@mkdir -p $(DATA_DIR)
	@echo "Pravaha v0.6 listening on http://127.0.0.1:$(PORT) — one client, then exit (data dir: $(DATA_DIR))..."
	$(LIVE) --record-events $(DATA_DIR)/live.log --listen 127.0.0.1:$(PORT) $(TCP_ELF)

replay: $(TCP_ELF)
	$(REPLAY) --events $(DATA_DIR)/live.log $(TCP_ELF)

reset:
	rm -rf $(DATA_DIR)

test: $(T1_ELF) $(TCP_ELF) build/namaste.elf
	PRAVAHA_ENGINE=$(if $(filter 1,$(NATIVE)),native,emu) PRAVAHA_NATIVE_RUN=$(SASSEMBLY_RUN) ./tests/run_tests.sh

# The generated modules still match their Python sources, and the Python models pass
gen-check:
	@mkdir -p build/gen
	@for m in "sankocha sankocha" "vistara vistara" "json vastupathana" "multipart bahukhanda" "session satrakosha" "accept svikriti" "h2 dvaya" "lipi lipi"; do \
		set -- $$m; \
		python3 tools/gen/gen_$$1.py build/gen/$$2.t1 > /dev/null || exit 1; \
		cmp build/gen/$$2.t1 src/$$2.t1 || { echo "src/$$2.t1 differs from what tools/gen/gen_$$1.py writes"; exit 1; }; \
		echo "src/$$2.t1 matches tools/gen/gen_$$1.py"; \
	done
	@for t in deflate inflate json multipart mpstream session accept h2; do python3 tools/gen/test_$$t.py || exit 1; done

bench: $(T1_ELF)
	./tests/bench.sh

build-t0: $(T0_ELF)

$(T0_ELF): $(T0_SRCS)
	@mkdir -p build
	cat $(T0_SRCS) > $(T0_FULL)
	sadhana $(T0_FULL) -o $(T0_ELF)

run-t0: $(T0_ELF)
	yantra-run $(T0_ELF)

app-t0:
	@if [ -z "$(FILE)" ]; then echo "Usage: make app-t0 FILE=examples/api_server.prv"; exit 1; fi
	@mkdir -p build
	@printf 'प्रवाहपाठः:\n' > build/app_buf.sas
	@od -An -tx1 -v "$(FILE)" | tr -s ' \n' '\n' | sed '/^$$/d; s/^/    ॥ अष्टकाः 0x/; s/$$/ ॥/' >> build/app_buf.sas
	@printf '    ॥ अष्टकाः 0x00 ॥\n' >> build/app_buf.sas
	@sed '/^प्रवाहपाठः:$$/,$$d' src/data_layout.sas > build/data_layout_custom.sas
	@cat build/app_buf.sas >> build/data_layout_custom.sas
	@cat src/main.sas src/io.sas src/event_loop.sas src/router.sas src/parser.sas build/data_layout_custom.sas > build/pravaha_app.sas
	@sadhana build/pravaha_app.sas -o build/pravaha_app.elf
	@yantra-run build/pravaha_app.elf
	@rm -f build/app_buf.sas build/data_layout_custom.sas build/pravaha_app.sas build/pravaha_app.elf

clean:
	rm -rf $(DATA_DIR) build
