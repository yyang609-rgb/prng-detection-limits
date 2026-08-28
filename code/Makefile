# Makefile for the thesis experiments.
# Run `make help` for the list of targets.

PY        := python3
GENS      := mt19937 pcg64 philox sfc64
BIG_GENS  := mt19937 pcg64 pcg64dxsm philox sfc64
ALL_GENS  := mt19937 pcg64 pcg64dxsm philox sfc64

OUTDIR := results
LOGDIR := logs

$(OUTDIR) $(LOGDIR):
	mkdir -p $@

.PHONY: help
help:
	@echo "Targets:"
	@echo "  smoke          run all experiments at toy size (1-2 minutes total)"
	@echo "  mc_pi          Monte Carlo pi experiment"
	@echo "  ising          2D Ising / Wolff experiment (Ferrenberg-Landau-Wong)"
	@echo "  nist_fp        SP 800-22 false-positive validation"
	@echo "  testu01        build the C TestU01 driver (requires libtestu01)"
	@echo "  headroom_emit  emit streams for headroom analysis (very large)"
	@echo "  clean          remove $(OUTDIR) and $(LOGDIR)"

.PHONY: smoke
smoke: | $(OUTDIR)
	$(PY) mc_pi.py --gen $(GENS) --samples 1e6 --reps 5 --out $(OUTDIR)/smoke_pi.csv
	$(PY) ising_wolff.py --gen pcg64 mt19937 --L 8 --therm 200 --measure 500 --reps 3 --out $(OUTDIR)/smoke_ising.csv
	$(PY) nist_false_positive.py --gen pcg64 --N-bits 1e5 --K-streams 200 --out $(OUTDIR)/smoke_nist.csv

.PHONY: mc_pi
mc_pi: | $(OUTDIR)
	$(PY) mc_pi.py --gen $(BIG_GENS) --samples 1e9 --reps 30 --out $(OUTDIR)/mc_pi.csv

.PHONY: ising
ising: | $(OUTDIR)
	$(PY) ising_wolff.py --gen $(BIG_GENS) --L 32 --therm 5000 --measure 50000 --reps 10 --out $(OUTDIR)/ising_L32.csv
	$(PY) ising_wolff.py --gen $(BIG_GENS) --L 64 --therm 5000 --measure 50000 --reps 10 --out $(OUTDIR)/ising_L64.csv

.PHONY: nist_fp
nist_fp: | $(OUTDIR)
	for n in 1e5 1e6 1e7 1e8 ; do \
	  $(PY) nist_false_positive.py --gen pcg64 --N-bits $$n --K-streams 1000 \
	      --out $(OUTDIR)/nist_fp_N$$n.csv ; \
	done

.PHONY: testu01
testu01: testu01_runner

testu01_runner: testu01_runner.c
	gcc -O2 -o $@ $< -ltestu01 -lprobdist -lmylib -lm
	@echo "Note: requires TestU01 to be installed at /usr/local"

.PHONY: headroom_emit
headroom_emit: | $(OUTDIR) $(LOGDIR)
	@echo "WARNING: this writes large binary files (~4 GB each)."
	@echo "After emitting, run testu01_runner SmallCrush on each file."
	for b in 16 24 32 48 64 96 128 ; do \
	  $(PY) headroom.py emit --gen lcg --bits $$b --bytes 4G > $(OUTDIR)/lcg_b$$b.bin ; \
	done

.PHONY: clean
clean:
	rm -rf $(OUTDIR) $(LOGDIR)
