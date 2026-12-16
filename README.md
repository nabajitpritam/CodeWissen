# CodeWissen

If you change a Python module, which other files should you check?

CodeWissen reads a source directory and builds an offline map of its imports. Pick a module to see who imports it, follow the shortest paths back to its dependents, or inspect the lines involved in a circular dependency.

## Try the example

The example is a small bookshop. Try `python demo/bookshop.py atlas journal journal`. The basket costs INR 629.55 after the three-item discount. Ordering two atlases fails because there is only one in stock.

To inspect the shop, run `python -m codewissen demo --limit 4 --forbid discounts:pricing` with Python 3.11 or newer. There are no runtime packages to install.

Open `wissen-report/index.html` and select **currency → Impact**. The example shows how an edit to currency can reach the bookshop command through pricing and checkout. Under **Findings**, open the boundary warning for discounts. The preview function in discounts calls pricing, which already imports discounts. Move `quote` into pricing, change its body to `return total(prices)` and remove the pricing import from discounts. Run the scan again to check.

## Scan a project

Replace `demo` with the directory on your project's import path, usually the parent of the main package. Use `-o before` to save a snapshot. After editing, run the scan with `-o after --baseline before/report.json` to compare module hashes and dependency edges.

- **Map** shows up to seven neighbors per side. The list below includes every matched import and line number.
- **Calls** matches names and aliases to possible definitions. Python can rebind names at runtime, so these links are estimates.
- **Findings** lists complex functions, repeated function bodies, possible unused assignments, unreachable statements and forbidden direct imports.
- **Coupling** ranks modules by distinct incoming and outgoing dependencies. A high count can be normal for shared utilities.

Use `--help` for options. With `--strict`, findings, cycles or skipped files produce exit code 1. Invalid arguments produce exit code 2.

## Limits

The parser reads UTF-8 Python files up to 2 MB each. It skips links and common build and environment directories. Conditional imports count even when their branches never run. Dynamic imports and package re-exports can leave gaps. Check **Snapshot** for skipped files before relying on the results.

Scan trusted checkouts. The analyzer does not import the project's code, but parsing unusually large syntax trees can exhaust resources. Reports include file paths and symbol names. Keep private reports local.

## Tests

Run `python -m unittest` for the analyzer and CLI. After generating the example above, run `node tests/ui.cjs` to check navigation and search logic. The optional browser test uses Playwright with Chromium. Run `python benchmark.py` to measure synthetic import rings on your machine.
