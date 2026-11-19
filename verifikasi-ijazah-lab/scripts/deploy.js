const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  // Tiga akun pertama dari `npx hardhat node` dijadikan validator PoA
  const [univ, akademik, admin] = await hre.ethers.getSigners();

  const ContractFactory = await hre.ethers.getContractFactory("VerifikasiIjazah");
  const contract = await ContractFactory.deploy(
    univ.address,
    akademik.address,
    admin.address
  );

  await contract.waitForDeployment();

  const address = await contract.getAddress();
  const network = await hre.ethers.provider.getNetwork();

  console.log("Deployment berhasil");
  console.log("Alamat kontrak:", address);
  console.log("Validator Universitas:", univ.address);
  console.log("Validator Akademik   :", akademik.address);
  console.log("Validator Admin      :", admin.address);

  const deploymentPath = path.join(__dirname, "..", "deployment.json");
  // Disimpan agar app.py (Streamlit) tahu alamat kontrak terbaru
  fs.writeFileSync(
    deploymentPath,
    JSON.stringify(
      {
        contract: "VerifikasiIjazah",
        address: address,
        chainId: Number(network.chainId),
        network: hre.network.name,
        validators: {
          universitas: univ.address,
          akademik: akademik.address,
          admin: admin.address,
        },
      },
      null,
      2
    )
  );
  console.log("Info deployment disimpan di", deploymentPath);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
