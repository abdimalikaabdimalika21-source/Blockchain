
const solc = require("solc");
const smtchecker = require("solc/smtchecker");
const smtsolver = require("solc/smtsolver");

const solver = smtsolver.availableSolvers.find(
    (item) => item.name === "z3"
);

const input = {
    language: "Solidity",
    sources: {
        "Tes.sol": {
            content: `
                pragma solidity ^0.8.20;

                contract Tes {
                    function penjumlahan(
                        uint256 a,
                        uint256 b
                    ) public pure returns (uint256) {
                        uint256 hasil = a + b;

                        assert(hasil >= a);

                        return hasil;
                    }
                }
            `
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

console.log("Compiler:", solc.version());
console.log("Solver:", solver ? solver.name : "Tidak ditemukan");
console.log("Memulai tes SMTChecker...");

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

if (output.errors) {
    for (const error of output.errors) {
        console.log("\n" + error.formattedMessage);
    }
}

if (output.contracts) {
    console.log("\nKompilasi tes berhasil.");
}
