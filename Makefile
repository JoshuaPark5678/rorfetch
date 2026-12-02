PREFIX ?= $(HOME)/.local
BINDIR := $(PREFIX)/bin
PROGRAM := $(CURDIR)/rorfetch

.PHONY: install uninstall test data doctor

install:
	install -d "$(BINDIR)"
	ln -sf "$(PROGRAM)" "$(BINDIR)/rorfetch"
	@echo "installed: $(BINDIR)/rorfetch"
	@echo "make sure $(BINDIR) is on your PATH"

uninstall:
	rm -f "$(BINDIR)/rorfetch"
	@echo "removed: $(BINDIR)/rorfetch"

test:
	python3 -m unittest discover -s tests -p 'test_*.py'

data:
	python3 tools/build_dataset.py

doctor:
	./rorfetch --doctor
