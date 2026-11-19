from block import Block


class Blockchain:

    def __init__(self):
        self.chain = []
        self.create_genesis_block()

    def create_genesis_block(self):
        genesis_block = Block(
            index=0,
            data={
                "message": "Genesis Block - Verifikasi Ijazah"
            },
            previous_hash="0"
        )

        self.chain.append(genesis_block)

    def add_ijazah(self, data: dict, authority: str):

        previous_block = self.chain[-1]

        new_block = Block(
            index=len(self.chain),
            data=data,
            previous_hash=previous_block.hash
        )

        # Menyimpan informasi authority
        new_block.authority = authority

        self.chain.append(new_block)

        return new_block

    def verify_ijazah(self, nomor_ijazah: str):

        for block in self.chain:

            if block.data.get("nomor_ijazah") == nomor_ijazah:
                return block

        return None

    def is_valid(self):

        for i in range(1, len(self.chain)):

            current = self.chain[i]
            previous = self.chain[i - 1]

            if current.hash != current.calculate_hash():
                return False

            if current.previous_hash != previous.hash:
                return False

        return True