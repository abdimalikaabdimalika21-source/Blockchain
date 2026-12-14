const fs = require("fs");
const solc = require("solc");
const smtchecker = require("solc/smtchecker");
const smtsolver = require("solc/smtsolver");

const solver = smtsolver.availableSolvers.find(
    item => item.name === "z3"
);

if (!solver) {
    throw new Error("Solver Z3 tidak ditemukan");
}

const source = fs.readFileSync(
    "./UjiFormalPenerbitan.sol",
    "utf8"
);

const input = {
    language: "Solidity",
    sources: {
        "UjiFormalPenerbitan.sol": {
            content: source
        }
    },
    settings: {
        modelChecker: {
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

const output = JSON.parse(
    solc.compile(JSON.stringify(input), {
        smtSolver: smtchecker.smtCallback(
            smtsolver.smtSolver,
            solver
        )
    })
);

fs.writeFileSync(
    "hasil-formal-penerbitan.json",
    JSON.stringify(output, null, 2)
);

console.log("Compiler:", solc.version());
console.log("Solver:", solver.name);

if (output.errors) {
    for (const error of output.errors) {
        console.log(error.formattedMessage);
    }
}

if (output.contracts) {
    console.log("Pengujian penerbitan selesai.");
}
