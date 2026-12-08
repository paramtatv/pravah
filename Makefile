# प्रवाह (Pravaha) v0.2 — 100% Sanskrit-Native Makefile (Sassembly v1.2.1 .t1 + T0 .sas)
# Zero Python! Uses native `sassembly-build` + `sassembly-run` (arm64 Mach-O, no emulator!)

SAS_BUILD ?= sassembly-build
SAS_RUN   ?= sassembly-run
SADHANA   ?= sadhana
YANTRA    ?= yantra-run
DATA_DIR  ?= data
APP_FILE  ?= examples/api_server.prv

BUILD_DIR := build
T1_ELF    := $(BUILD_DIR)/pravaha_t1.elf
T0_SAS    := $(BUILD_DIR)/pravaha_full.sas
T0_ELF    := $(BUILD_DIR)/pravaha.elf
APP_SAS   := $(BUILD_DIR)/app_buf.sas

.PHONY: all build run reset test bench build-t0 run-t0 clean

all: build

# --- Primary Native Sassembly v1.2.1 (.t1) Target (Apple Silicon / x86_64 Native, Persistent Event Log) ---
build:
	@mkdir -p $(BUILD_DIR)
	@$(SAS_BUILD) -o $(T1_ELF) src/pravaha.t1

run: build
	@mkdir -p $(DATA_DIR)
	@YANTRA_FILES=$(CURDIR)/$(DATA_DIR) $(SAS_RUN) $(T1_ELF)

reset:
	@rm -rf $(DATA_DIR)

test: build
	@sh tests/run_tests.sh

bench: build
	@sh tests/bench.sh

# --- T0 Bare-Metal RV64I Assembly (.sas) Target ---
$(APP_SAS): $(APP_FILE)
	@mkdir -p $(BUILD_DIR)
	@printf 'प्रवाहपत्रम्ॱॱ\n' > $(APP_SAS)
	@od -An -tu1 -v $(APP_FILE) | tr -s ' \n' '\n' | awk ' \
	  BEGIN { split("० १ २ ३ ४ ५ ६ ७ ८ ९", d, " "); n=0; line="" } \
	  /^[0-9]+$$/ { \
	    s = $$1; out = ""; \
	    for (i=1; i<=length(s); i++) out = out d[substr(s,i,1)+1]; \
	    line = (n==0 ? out : line " " out); n++; \
	    if (n==24) { print "॥ अष्टकाः " line " ॥"; n=0; line="" } \
	  } \
	  END { \
	    if (n>0) print "॥ अष्टकाः " line " ० ॥"; \
	    else print "॥ अष्टकाः ० ॥"; \
	  }' >> $(APP_SAS)

build-t0: $(APP_SAS)
	@mkdir -p $(BUILD_DIR)
	@cat src/main.sas src/io.sas src/event_loop.sas src/router.sas src/parser.sas src/data_layout.sas $(APP_SAS) > $(T0_SAS)
	@$(SADHANA) $(T0_SAS) $(T0_ELF)

run-t0: build-t0
	@$(YANTRA) $(T0_ELF)

clean:
	@rm -rf $(DATA_DIR) $(APP_SAS) $(T1_ELF) $(T0_SAS) $(T0_ELF)
