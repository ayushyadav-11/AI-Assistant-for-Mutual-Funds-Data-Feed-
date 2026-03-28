
import asyncio
import sys
from pathlib import Path

# Add parent dir to path to import mcp_client
sys.path.append(str(Path(__file__).parent))

from mcp_client import MCPClient

async def check_typos():
    server_path = str(Path(__file__).parent.parent / "enhanced-mysql-mcp" / "server.py")
    client = MCPClient(server_path)
    async with client.connect():
        print("Searching for 'BNS'...")
        bns = await client.query_database("SELECT amc_code, amc, fund FROM amc_master WHERE fund LIKE '%BNS%' OR amc LIKE '%BNS%'")
        print(f"BNS: {bns}")
        
        print("\nSearching for 'BNP'...")
        bnp = await client.query_database("SELECT amc_code, amc, fund FROM amc_master WHERE fund LIKE '%BNP%' OR amc LIKE '%BNP%'")
        print(f"BNP: {bnp}")
        
        print("\nSearching for 'Paribas'...")
        paribas = await client.query_database("SELECT amc_code, amc, fund FROM amc_master WHERE fund LIKE '%Paribas%' OR amc LIKE '%Paribas%'")
        print(f"Paribas: {paribas}")

if __name__ == "__main__":
    asyncio.run(check_typos())
