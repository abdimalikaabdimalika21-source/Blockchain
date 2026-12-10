
const fs = require("fs");
const path = require("path");

const solc = require("solc");
const smtchecker = require("solc/smtchecker");
const smtsolver = require("solc/smtsolver");

const FILE = "contracts/UjiFormalPersetujuan.sol";
const CONTRACT = "UjiFormalPersetujuan";

console.log("======================================");
console.log("     FORMAL VERIFICATION - CHC");
console.log("======================================");

const solver = smtsolver.availableSolvers.find(
    (item) => item.name === "z3"
);

if (!solver) {
    console.error("Z3 tidak ditemukan.");
    process.exit(1);
}

const sourcePath = path.resolve(FILE);

if (!fs.existsSync(sourcePath)) {
    console.error("File pengujian tidak ditemukan.");
    process.exit(1);
}

const sourceCode = fs.readFileSync(sourcePath, "utf8");

console.log("Compiler :", solc.version());
console.log("Solver   :", solver.name);
console.log("Kontrak  :", CONTRACT);

const input = {
    language: "Solidity",

    sources: {
        [FILE]: {
            content: sourceCode
        }
    },

    settings: {
        modelChecker: {
            contracts: {
                [FILE]: [CONTRACT]
            },

            engine: "chc",
            solvers: ["smtlib2"],
            targets: ["assert"],
            timeout: 20000
        },

        outputSelection: {
            "*": {
                "*": ["abi"]
            }
        }
    }
};

console.log("\nMemulai SMTChecker...\n");

try {
    const result = solc.compile(
        JSON.stringify(input),
        {
            smtSolver: smtchecker.smtCallback(
                smtsolver.smtSolver,
                solver
            )
        }
    );

    const output = JSON.parse(result);

    let hasError = false;

    if (output.errors) {
        for (const item of output.errors) {
            console.log(
                "\n[" + item.severity.toUpperCase() + "]"
            );

            console.log(item.formattedMessage);

            if (item.severity === "error") {
                hasError = true;
            }
        }
    }

    const success = Boolean(output.contracts) && !hasError;

    console.log("\n======================================");

    console.log(
        success
            ? "Kompilasi pengujian berhasil."
            : "Kompilasi pengujian gagal."
    );

    fs.writeFileSync(
        "hasil-formal.json",
        JSON.stringify(output, null, 2)
    );

    console.log("Hasil disimpan di hasil-formal.json");
    console.log("======================================");

} catch (error) {
    console.error("Kesalahan:", error.message);
}
