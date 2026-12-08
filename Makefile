# प्रवाह (Pravaha) — 100% Pure Sanskrit-Native Makefile (ZERO Python!)
# Requires only native `sadhana` and `yantra-run` binaries.

SADHANA  ?= sadhana
YANTRA   ?= yantra-run
APP_FILE ?= examples/api_server.prv

BUILD_DIR := build
FULL_SAS  := $(BUILD_DIR)/pravaha_full.sas
ELF_OUT   := $(BUILD_DIR)/pravaha.elf
APP_SAS   := $(BUILD_DIR)/app_buf.sas

.PHONY: all build run app test bench clean

all: build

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

build: $(APP_SAS)
	@mkdir -p $(BUILD_DIR)
	@cat src/main.sas src/io.sas src/event_loop.sas src/router.sas src/parser.sas src/data_layout.sas $(APP_SAS) > $(FULL_SAS)
	@$(SADHANA) $(FULL_SAS) $(ELF_OUT)

run: build
	@$(YANTRA) $(ELF_OUT)

app:
	@$(MAKE) build APP_FILE="$(FILE)"
	@$(YANTRA) $(ELF_OUT)

test: build
	@sh tests/run_tests.sh

bench: build
	@sh tests/bench.sh

clean:
	@rm -f $(APP_SAS) $(FULL_SAS) $(ELF_OUT)
