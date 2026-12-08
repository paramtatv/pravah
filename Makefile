# प्रवाह (Pravaha) v0.3 — 100% Pure Sassembly v1.2.1 (.t1) Async Backend + Live TCP HTTP/1.1 Server
# Zero Python, Zero V8, Zero node_modules, Zero C/Rust runtime

T1_SRCS  := src/http11.t1 src/pravaha.t1
T1_ELF   := build/pravaha_t1.elf
TCP_SRCS := src/http11.t1 src/pravaha_tcp.t1
TCP_ELF  := build/pravaha_tcp.elf
DATA_DIR := data
PORT     ?= 8080

# Legacy T0 (.sas) modules (still supported via make build-t0 / run-t0 / app)
T0_SRCS  := src/main.sas src/io.sas src/event_loop.sas src/router.sas src/parser.sas src/data_layout.sas
T0_FULL  := build/pravaha_full.sas
T0_ELF   := build/pravaha.elf

.PHONY: all build run cli serve replay reset test bench build-t0 run-t0 app clean

all: build

build: $(T1_ELF) $(TCP_ELF)

$(T1_ELF): $(T1_SRCS)
	@mkdir -p build
	sassembly-build --entry प्रवाहः मुख्यम् -o $(T1_ELF) $(T1_SRCS)

$(TCP_ELF): $(TCP_SRCS)
	@mkdir -p build
	sassembly-build --entry प्रवाहजालम् मुख्यम् -o $(TCP_ELF) $(TCP_SRCS)

run: $(T1_ELF)
	@mkdir -p $(DATA_DIR)
	YANTRA_FILES=$(PWD)/$(DATA_DIR) sassembly-run $(T1_ELF)

cli: $(T1_ELF)
	@mkdir -p $(DATA_DIR)
	YANTRA_FILES=$(PWD)/$(DATA_DIR) sassembly-run $(T1_ELF) $(ARGS)

# Live Loopback TCP HTTP/1.1 Server (pure Sassembly — zero Python!) + event recording for replay
serve: $(TCP_ELF)
	@mkdir -p $(DATA_DIR)
	@echo "Listening on http://127.0.0.1:$(PORT) (recording deterministic event log to $(DATA_DIR)/live.log)..."
	yantra-run --record-events $(DATA_DIR)/live.log --listen 127.0.0.1:$(PORT) $(TCP_ELF)

# Deterministic offline replay of the last recorded live TCP HTTP session (zero network!)
replay: $(TCP_ELF)
	yantra-run --events $(DATA_DIR)/live.log $(TCP_ELF)

reset:
	rm -rf $(DATA_DIR)

test: $(T1_ELF) $(TCP_ELF)
	./tests/run_tests.sh

bench: $(T1_ELF)
	./tests/bench.sh

# Legacy T0 (.sas) targets using sadhana + yantra-run
build-t0: $(T0_ELF)

$(T0_ELF): $(T0_SRCS)
	@mkdir -p build
	cat $(T0_SRCS) > $(T0_FULL)
	sadhana $(T0_FULL) -o $(T0_ELF)

run-t0: $(T0_ELF)
	yantra-run $(T0_ELF)

app:
	@if [ -z "$(FILE)" ]; then echo "Usage: make app FILE=examples/api_server.prv"; exit 1; fi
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
	rm -rf $(DATA_DIR) build/app_buf.sas build/data_layout_custom.sas build/pravaha_app.sas build/pravaha_app.elf
