"""Data export utilities for scraped content."""

import json
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import pandas as pd


class DataExporter:
    """Export scraped data to various formats."""

    def __init__(self, output_dir: str = "data/exports"):
        """
        Initialize exporter.

        Args:
            output_dir: Directory for output files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _get_timestamp(self) -> str:
        """Get timestamp for filename."""
        return datetime.now().strftime("%Y%m%d_%H%M%S")

    def export_json(
        self,
        data: Union[List, Dict],
        filename: Optional[str] = None,
        indent: int = 2,
    ) -> str:
        """
        Export data to JSON file.

        Args:
            data: Data to export
            filename: Output filename (auto-generated if None)
            indent: JSON indentation

        Returns:
            Path to exported file
        """
        if filename is None:
            filename = f"scraped_data_{self._get_timestamp()}.json"

        filepath = self.output_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False, default=str)

        return str(filepath)

    def export_csv(
        self,
        data: List[Dict[str, Any]],
        filename: Optional[str] = None,
    ) -> str:
        """
        Export data to CSV file.

        Args:
            data: List of dictionaries to export
            filename: Output filename

        Returns:
            Path to exported file
        """
        if not data:
            raise ValueError("No data to export")

        if filename is None:
            filename = f"scraped_data_{self._get_timestamp()}.csv"

        filepath = self.output_dir / filename
        fieldnames = list(data[0].keys())

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

        return str(filepath)

    def export_excel(
        self,
        data: Union[List[Dict], Dict[str, List]],
        filename: Optional[str] = None,
        sheet_name: str = "Sheet1",
    ) -> str:
        """
        Export data to Excel file.

        Args:
            data: Data to export
            filename: Output filename
            sheet_name: Sheet name

        Returns:
            Path to exported file
        """
        if filename is None:
            filename = f"scraped_data_{self._get_timestamp()}.xlsx"

        filepath = self.output_dir / filename

        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            df = pd.DataFrame(data)

        df.to_excel(filepath, sheet_name=sheet_name, index=False)
        return str(filepath)

    def export_xml(
        self,
        data: Union[List[Dict], Dict],
        root_tag: str = "data",
        item_tag: str = "item",
        filename: Optional[str] = None,
    ) -> str:
        """
        Export data to XML file.

        Args:
            data: Data to export
            root_tag: Root XML tag
            item_tag: Tag for list items
            filename: Output filename

        Returns:
            Path to exported file
        """
        if filename is None:
            filename = f"scraped_data_{self._get_timestamp()}.xml"

        filepath = self.output_dir / filename

        root = ET.Element(root_tag)

        if isinstance(data, dict):
            self._dict_to_xml(data, root)
        elif isinstance(data, list):
            for item in data:
                item_elem = ET.SubElement(root, item_tag)
                self._dict_to_xml(item, item_elem)

        tree = ET.ElementTree(root)
        tree.write(filepath, encoding="utf-8", xml_declaration=True)

        return str(filepath)

    def _dict_to_xml(self, data: Dict, parent: ET.Element):
        """Convert dictionary to XML elements."""
        for key, value in data.items():
            if isinstance(value, dict):
                child = ET.SubElement(parent, str(key))
                self._dict_to_xml(value, child)
            elif isinstance(value, list):
                for item in value:
                    child = ET.SubElement(parent, str(key))
                    if isinstance(item, dict):
                        self._dict_to_xml(item, child)
                    else:
                        child.text = str(item)
            else:
                child = ET.SubElement(parent, str(key))
                child.text = str(value) if value is not None else ""

    def export_multiple_formats(
        self,
        data: List[Dict[str, Any]],
        base_filename: Optional[str] = None,
        formats: Optional[List[str]] = None,
    ) -> Dict[str, str]:
        """
        Export data to multiple formats at once.

        Args:
            data: Data to export
            base_filename: Base filename without extension
            formats: List of formats (json, csv, excel, xml)

        Returns:
            Dict mapping format to file path
        """
        if formats is None:
            formats = ["json", "csv"]

        if base_filename is None:
            base_filename = f"scraped_data_{self._get_timestamp()}"

        results = {}

        if "json" in formats:
            results["json"] = self.export_json(data, f"{base_filename}.json")

        if "csv" in formats:
            try:
                results["csv"] = self.export_csv(data, f"{base_filename}.csv")
            except ValueError:
                pass  # Skip if no data

        if "excel" in formats:
            try:
                results["excel"] = self.export_excel(data, f"{base_filename}.xlsx")
            except Exception:
                pass

        if "xml" in formats:
            results["xml"] = self.export_xml(data, filename=f"{base_filename}.xml")

        return results