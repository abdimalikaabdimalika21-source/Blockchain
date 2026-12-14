
const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  // Pastikan jaringan yang digunakan adalah Sepolia
  const network = await hre.ethers.provider.getNetwork();

  if (Number(network.chainId) !== 11155111) {
    throw new Error("Deployment dibatalkan: jaringan bukan Sepolia!");
  }

  // Ambil akun deployer
  const [deployer] = await hre.ethers.getSigners();
  const deployerAddress = await deployer.getAddress();

  // Ambil alamat tiga validator dari .env
  const univ = process.env.VALIDATOR_UNIV;
  const akademik = process.env.VALIDATOR_AKADEMIK;
  const admin = process.env.VALIDATOR_ADMIN;

  if (!univ || !akademik || !admin) {
    throw new Error("Alamat validator belum lengkap di .env");
  }

  const validators = [univ, akademik, admin];

  for (const address of validators) {
    if (!hre.ethers.isAddress(address)) {
      throw new Error("Alamat validator tidak valid: " + address);
    }
  }

  if (new Set(validators.map(a => a.toLowerCase())).size !== 3) {
    throw new Error("Ketiga alamat validator harus berbeda!");
  }

  console.log("Jaringan:", hre.network.name);
  console.log("Chain ID:", Number(network.chainId));
  console.log("Deployer:", deployerAddress);

  const ContractFactory =
    await hre.ethers.getContractFactory("VerifikasiIjazah");

  const contract = await ContractFactory.deploy(
    univ,
    akademik,
    admin
  );

  const txHash = contract.deploymentTransaction().hash;

  console.log("Transaction hash:", txHash);

  await contract.waitForDeployment();

  const address = await contract.getAddress();

  console.log("\nDeployment berhasil!");
  console.log("Alamat kontrak:", address);
  console.log("Validator Universitas:", univ);
  console.log("Validator Akademik:", akademik);
  console.log("Validator Admin:", admin);

  const deploymentPath = path.join(__dirname, "..", "deployment.json");

  fs.writeFileSync(
    deploymentPath,
    JSON.stringify(
      {
        contract: "VerifikasiIjazah",
        address,
        chainId: Number(network.chainId),
        network: hre.network.name,
        transactionHash: txHash,
        deployer: deployerAddress,
        validators: {
          universitas: univ,
          akademik,
          admin
        }
      },
      null,
      2
    )
  );

  console.log("Info deployment disimpan di:", deploymentPath);
}

main().catch(error => {
  console.error("Deployment gagal:", error.message);
  process.exitCode = 1;
});
