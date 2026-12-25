DEBUG = FALSE

GCC = nspire-gcc
AS  = nspire-as
GXX = nspire-g++
LD  = nspire-ld
GENZEHN = genzehn

GCCFLAGS = -Os -Wall -W -marm
# Local change (bucket 2.2): GCC 14 turns old-C warnings (implicit declarations,
# int<->pointer conversions) into errors. -fpermissive restores the pre-GCC-14
# behaviour the original 2.4 build was compiled with.
GCCFLAGS += -fpermissive
# GCC >= 10 defaults to -fno-common; nDoom defines some globals in several files
# (e.g. tpreport), which then fails at link time. -fcommon restores old behaviour.
GCCFLAGS += -fcommon
# Bucket 2.13: include the int8 network's golden self-test (T key). Drop for the final build.
GCCFLAGS += -DAGENT_NET_SELFTEST
LDFLAGS =
ZEHNFLAGS = --name "ndoom" --240x320-support true

ifeq ($(DEBUG),FALSE)
	GCCFLAGS += -Os
else
	GCCFLAGS += -O0 -g
endif

OBJS = $(patsubst %.c, %.o, $(shell find . -name \*.c))
OBJS += $(patsubst %.cpp, %.o, $(shell find . -name \*.cpp))
OBJS += $(patsubst %.S, %.o, $(shell find . -name \*.S))
EXE = ndoom
DISTDIR = .
vpath %.tns $(DISTDIR)
vpath %.elf $(DISTDIR)

all: $(EXE).tns

# Bucket 2.14 (D-027): the int8 network is the hot loop; build it for speed, not size.
# (The later -O3 overrides the global -Os for this file only.)
agent_net.o: agent_net.c agent_net.h agent_net_weights.h agent_net_golden.h
	$(GCC) $(GCCFLAGS) -O3 -funroll-loops -c $< -o $@

%.o: %.c
	$(GCC) $(GCCFLAGS) -c $< -o $@

%.o: %.cpp
	$(GXX) $(GCCFLAGS) -c $< -o $@
	
%.o: %.S
	$(AS) -c $< -o $@

$(EXE).elf: $(OBJS)
	mkdir -p $(DISTDIR)
	$(LD) $^ -o $@ $(LDFLAGS)

$(EXE).tns: $(EXE).elf
	$(GENZEHN) --input $^ --output $@.zehn $(ZEHNFLAGS)
	make-prg $@.zehn $@
	rm $@.zehn

clean:
	rm -f $(OBJS) $(DISTDIR)/$(EXE).tns $(DISTDIR)/$(EXE).elf $(DISTDIR)/$(EXE).zehn
