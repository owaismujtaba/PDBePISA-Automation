import asyncio
import csv
import logging
import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from typing import List, Optional
from playwright.async_api import async_playwright

# ==============================================================================
# LOGGING CONFIGURATION
# ==============================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("pisa_automation.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ==============================================================================
# DATA MODELS
# ==============================================================================
@dataclass
class PisaResidue:
    """Represents a single interfacing residue record."""
    Structure: str
    HSDC: str
    ASA: str
    BSA: str
    BSA_Score: str
    SolvationEnergy: str

# ==============================================================================
# UTILITY CLASSES
# ==============================================================================
class CSVManager:
    """Handles writing data records to CSV files."""
    
    @staticmethod
    def write_residues(residues: List[PisaResidue], filename: str):
        if not residues:
            logger.warning(f"No data to write for {filename}")
            return
            
        # Ensure results directory exists
        results_dir = "results"
        os.makedirs(results_dir, exist_ok=True)
        file_path = os.path.join(results_dir, filename)
            
        fieldnames = ["Structure", "HSDC", "ASA", "BSA", "BSA_Score", "SolvationEnergy"]
        try:
            with open(file_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for res in residues:
                    writer.writerow(asdict(res))
            logger.info(f"Successfully saved {len(residues)} records to {file_path}")
        except Exception as e:
            logger.error(f"Failed to write CSV {file_path}: {e}")

class XMLParser:
    """Parses PISA XML content into PisaResidue objects."""
    
    @staticmethod
    def parse_residue_node(node: ET.Element) -> List[PisaResidue]:
        residues = []
        if node is None:
            return residues
            
        for res_el in node.findall("RESIDUE"):
            residues.append(PisaResidue(
                Structure=res_el.findtext("STRUCTURE", ""),
                HSDC=res_el.findtext("HSDC", ""),
                ASA=res_el.findtext("SOLVENTACCESSIBLEAREA", ""),
                BSA=res_el.findtext("BURIEDSURFACEAREA", ""),
                BSA_Score=res_el.findtext("BURIEDSURFACEAREASCORE", ""),
                SolvationEnergy=res_el.findtext("SOLVATIONENERGY", "")
            ))
        return residues

# ==============================================================================
# CORE BOT LOGIC
# ==============================================================================
class PisaBot:
    """Orchestrates the PISA automation workflow."""
    
    def __init__(self, pdb_ids: List[str], headless: bool = False):
        self.pdb_ids = pdb_ids
        self.headless = headless
        self.home_url = "https://www.ebi.ac.uk/pdbe/pisa/"

    async def start_batch(self):
        """Starts the batch process for all PDB IDs."""
        async with async_playwright() as p:
            logger.info("Initializing browser...")
            browser = await p.chromium.launch(
                headless=self.headless, 
                args=["--no-sandbox", "--disable-dev-shm-usage"]
            )
            page = await browser.new_page()
            
            for pdb_id in self.pdb_ids:
                logger.info(f"--- STARTING PDB: {pdb_id} ---")
                try:
                    await self._process_single_pdb(page, pdb_id)
                except Exception as e:
                    logger.error(f"Error processing {pdb_id}: {e}", exc_info=True)
                await asyncio.sleep(2) # Cooldown
                
            logger.info("Batch processing finished.")
            await browser.close()

    async def _process_single_pdb(self, page, pdb_id: str):
        """Workflow for a single PDB ID."""
        # 1. Navigation
        await page.goto(self.home_url)
        if await page.get_by_role("button", name="Launch PDBePisa").is_visible():
            await page.get_by_role("button", name="Launch PDBePisa").click()
            
        # 2. Query
        logger.info(f"[{pdb_id}] Entering PDB ID and analyzing...")
        await page.locator('input[name="edt_pdbcode"]').wait_for()
        await page.locator('input[name="edt_pdbcode"]').fill(pdb_id.lower())
        await page.locator('button[name="btn_submit_pdb"]').click()
        
        # 3. Drill down to Details
        logger.info(f"[{pdb_id}] Navigating to Interface details...")
        await page.locator('button[title="interfaces"]').wait_for()
        await page.locator('button[title="interfaces"]').click()
        
        details_btn = page.locator('button:has-text("Details")').first
        await details_btn.wait_for()
        await details_btn.click()
        
        # 4. Extract XML
        await self._extract_data(page, pdb_id)

    async def _extract_data(self, page, pdb_id: str):
        """Triggers XML and saves results using utility classes."""
        logger.info(f"[{pdb_id}] Fetching XML content...")
        xml_btn = page.locator('button:has-text("XML")').first
        await xml_btn.wait_for()
        
        async with page.expect_popup() as popup_info:
            await xml_btn.click()
        xml_page = await popup_info.value
        await xml_page.wait_for_load_state()
        
        # Extract content
        xml_text = await xml_page.evaluate("() => document.querySelector('pre') ? document.querySelector('pre').innerText : document.documentElement.innerText")
        xml_text = xml_text.strip()
        
        # Handle browser-level HTML wrapping of XML
        if not xml_text.startswith("<?xml"):
            html = await xml_page.content()
            if "<RESIDUES" in html:
                xml_text = html[html.find("<RESIDUES"): html.rfind("</RESIDUES>") + 11]

        # Parse and Save
        try:
            root = ET.fromstring(xml_text)
            
            # Extract Structure 1
            res1_list = XMLParser.parse_residue_node(root.find("RESIDUE1"))
            CSVManager.write_residues(res1_list, f"{pdb_id}_structure_1.csv")
            
            # Extract Structure 2
            res2_list = XMLParser.parse_residue_node(root.find("RESIDUE2"))
            CSVManager.write_residues(res2_list, f"{pdb_id}_structure_2.csv")
            
        except ET.ParseError as e:
            logger.error(f"[{pdb_id}] XML Error: {e}")
            
        await xml_page.close()

import yaml

# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
def load_config(config_path="config.yaml") -> List[str]:
    """Loads PDB IDs from the yaml configuration file."""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
            pdb_ids = config.get("pdbids", [])
            # Handle case where it might be a dictionary or list
            if isinstance(pdb_ids, dict):
                return list(pdb_ids.keys())
            return pdb_ids if isinstance(pdb_ids, list) else []
    except Exception as e:
        logger.error(f"Failed to load config from {config_path}: {e}")
        return []

if __name__ == "__main__":
    # 1. Load PDB IDs from YAML
    target_pdbs = load_config()
    
    if not target_pdbs:
        logger.error("No PDB IDs found in config.yaml. Please ensure the file exists and has a 'pdbids' list.")
    else:
        logger.info(f"Loaded {len(target_pdbs)} PDB IDs from config: {target_pdbs}")
        # 2. Initialize and Run Bot
        bot = PisaBot(pdb_ids=target_pdbs, headless=False)
        asyncio.run(bot.start_batch())
