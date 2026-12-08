"""Semantic Ontology for the file processor.

Defines target fields, their synonyms, semantic descriptions, and validation rules.
This is the knowledge base that the LLM uses to semantically match source columns
to target fields.
"""

from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class FieldCategory(str, Enum):
    """Categories of target fields."""
    IDENTIFIER = "identifier"
    NAME = "name"
    DESCRIPTION = "description"
    NUMERIC = "numeric"
    CURRENCY = "currency"
    DATE = "date"
    ENUM = "enum"
    URL = "url"
    LIST = "list"


class OntologyField(BaseModel):
    """A single field in the target ontology."""
    name: str
    category: FieldCategory = FieldCategory.NAME
    description: str = ""
    synonyms: list[str] = Field(default_factory=list)
    semantic_hints: list[str] = Field(default_factory=list)
    required: bool = True
    validation: dict = Field(default_factory=dict)
    examples: list[str] = Field(default_factory=list)


class Ontology(BaseModel):
    """The complete semantic ontology for a domain."""
    domain: str
    description: str = ""
    fields: list[OntologyField] = Field(default_factory=list)
    
    def get_field(self, name: str) -> Optional[OntologyField]:
        """Get a field by name."""
        for field in self.fields:
            if field.name == name:
                return field
        return None
    
    def get_all_synonyms(self) -> dict[str, str]:
        """Get a mapping of all synonyms to their canonical field names."""
        mapping = {}
        for field in self.fields:
            mapping[field.name.lower()] = field.name
            for syn in field.synonyms:
                mapping[syn.lower()] = field.name
        return mapping


# --- Product Domain Ontology ---

PRODUCT_ONTOLOGY = Ontology(
    domain="products",
    description="Hardware product data (HDDs, SSDs, GPUs, etc.)",
    fields=[
        OntologyField(
            name="id",
            category=FieldCategory.IDENTIFIER,
            description="Unique record identifier",
            synonyms=["id", "record_id", "item_id", "product_id", "sku"],
            semantic_hints=["unique", "identifier", "primary key"],
            required=True,
        ),
        OntologyField(
            name="brand",
            category=FieldCategory.NAME,
            description="Manufacturer or brand name of the product",
            synonyms=["brand", "manufacturer", "mfr", "brandName", "maker", "vendor", "producer"],
            semantic_hints=["company that makes the product", "brand name", "manufacturer"],
            required=True,
            examples=["Seagate", "WD", "HPE", "Samsung"],
        ),
        OntologyField(
            name="title",
            category=FieldCategory.NAME,
            description="Product name or title",
            synonyms=["title", "name", "product_name", "ProductTitle", "product", "item_name"],
            semantic_hints=["product name", "what the product is called", "title"],
            required=True,
            examples=["WD Red 2TB 3.5\" NAS HDD", "Seagate Constellation 2TB"],
        ),
        OntologyField(
            name="description",
            category=FieldCategory.DESCRIPTION,
            description="Product description or details",
            synonyms=["description", "details", "desc", "product_description", "DescriptionText", "info"],
            semantic_hints=["long text about the product", "details", "specifications"],
            required=False,
        ),
        OntologyField(
            name="price",
            category=FieldCategory.CURRENCY,
            description="Product price (numeric, no currency symbol)",
            synonyms=["price", "amount", "amt", "list_price", "priceAmount", "cost", "msrp"],
            semantic_hints=["how much it costs", "price in numbers", "monetary value"],
            required=True,
            validation={"min": 0, "max": 100000},
            examples=["221.45", "1053.39"],
        ),
        OntologyField(
            name="priceCurrency",
            category=FieldCategory.ENUM,
            description="Currency code (ISO 4217, 3 uppercase letters)",
            synonyms=["currency", "cur", "currency_code", "priceCurrency", "ccy"],
            semantic_hints=["currency code", "USD, EUR, INR", "3-letter currency"],
            required=True,
            validation={"pattern": "^[A-Z]{3}$"},
            examples=["USD", "EUR", "INR", "SEK"],
        ),
        OntologyField(
            name="url",
            category=FieldCategory.URL,
            description="Product URL or link",
            synonyms=["url", "link", "product_url", "productUrl", "web", "website"],
            semantic_hints=["web address", "link to the product", "URL"],
            required=False,
        ),
        OntologyField(
            name="model",
            category=FieldCategory.NAME,
            description="Model name of the product",
            synonyms=["model", "mdl", "modelName", "Model", "model_name"],
            semantic_hints=["model name", "specific model", "product model"],
            required=False,
            examples=["WD Red", "ST2000NM0033"],
        ),
        OntologyField(
            name="model_number",
            category=FieldCategory.IDENTIFIER,
            description="Model number or part number",
            synonyms=["model_number", "mpn", "PartNo", "pn", "manufacturer_part_number", "part_number", "sku"],
            semantic_hints=["part number", "model number", "SKU", "unique product code"],
            required=False,
            examples=["ST2000NM0033", "WD20EFRX"],
        ),
        OntologyField(
            name="product_type",
            category=FieldCategory.ENUM,
            description="Product category or type",
            synonyms=["product_type", "category", "Type", "cat", "productCategory", "type"],
            semantic_hints=["what kind of product", "category", "type of hardware"],
            required=False,
            examples=["HDD", "SSD", "GPU", "RAM"],
        ),
        OntologyField(
            name="chipset_name",
            category=FieldCategory.NAME,
            description="Chipset or controller name",
            synonyms=["chipset_name", "chipset", "Chipset", "chip", "controller"],
            semantic_hints=["chipset", "controller", "processor"],
            required=False,
        ),
        OntologyField(
            name="vram_gb",
            category=FieldCategory.NUMERIC,
            description="Video RAM or memory size in GB",
            synonyms=["vram_gb", "vram", "MemorySizeGB", "video_memory_gb", "memory_gb", "vramGb"],
            semantic_hints=["memory in GB", "VRAM", "video memory", "RAM size"],
            required=False,
            validation={"min": 0, "max": 128},
        ),
        OntologyField(
            name="storage_gb",
            category=FieldCategory.NUMERIC,
            description="Storage capacity in GB",
            synonyms=["storage_gb", "capacity_gb", "CapacityGB", "cap_gb", "capacityGb", "size_gb"],
            semantic_hints=["storage in GB", "capacity", "size in GB"],
            required=False,
            validation={"min": 1, "max": 10000},
        ),
        OntologyField(
            name="read_speed_mb_s",
            category=FieldCategory.NUMERIC,
            description="Read speed in MB/s",
            synonyms=["read_speed_mb_s", "readSpeedMbps", "ReadMBs", "rd_mbs", "read_mbs", "read_speed"],
            semantic_hints=["read speed", "MB/s read", "sequential read"],
            required=False,
            validation={"min": 0, "max": 10000},
        ),
        OntologyField(
            name="write_speed_mb_s",
            category=FieldCategory.NUMERIC,
            description="Write speed in MB/s",
            synonyms=["write_speed_mb_s", "writeSpeedMbps", "WriteMBs", "wr_mbs", "write_mbs", "write_speed"],
            semantic_hints=["write speed", "MB/s write", "sequential write"],
            required=False,
            validation={"min": 0, "max": 10000},
        ),
        OntologyField(
            name="bus_type",
            category=FieldCategory.ENUM,
            description="Bus standard or interface type",
            synonyms=["bus_type", "bus", "Bus", "bus_standard", "busType"],
            semantic_hints=["bus type", "SATA, NVMe, PCIe", "interface standard"],
            required=False,
            examples=["SATA", "NVMe", "PCIe", "SAS"],
        ),
        OntologyField(
            name="interface_type",
            category=FieldCategory.ENUM,
            description="Physical interface type",
            synonyms=["interface_type", "interface", "Interface", "iface", "interfaceType"],
            semantic_hints=["physical interface", "connector type", "port type"],
            required=False,
            examples=["SATA", "M.2", "PCIe"],
        ),
        OntologyField(
            name="width_mm",
            category=FieldCategory.NUMERIC,
            description="Width in millimeters",
            synonyms=["width_mm", "widthMm", "WidthMM", "w_mm", "width"],
            semantic_hints=["width in mm", "physical width"],
            required=False,
        ),
        OntologyField(
            name="length_mm",
            category=FieldCategory.NUMERIC,
            description="Length or depth in millimeters",
            synonyms=["length_mm", "depthMm", "LengthMM", "l_mm", "length", "depth"],
            semantic_hints=["length in mm", "depth in mm", "physical length"],
            required=False,
        ),
        OntologyField(
            name="height_mm",
            category=FieldCategory.NUMERIC,
            description="Height in millimeters",
            synonyms=["height_mm", "heightMm", "HeightMM", "h_mm", "height"],
            semantic_hints=["height in mm", "physical height"],
            required=False,
        ),
        OntologyField(
            name="weight_g",
            category=FieldCategory.NUMERIC,
            description="Weight in grams",
            synonyms=["weight_g", "weightG", "WeightG", "wt_g", "weight"],
            semantic_hints=["weight in grams", "how heavy"],
            required=False,
        ),
        OntologyField(
            name="storage_connection_type",
            category=FieldCategory.ENUM,
            description="Storage connection type",
            synonyms=["storage_connection_type", "connector", "Connector", "conn", "connectionType"],
            semantic_hints=["connector type", "connection", "port"],
            required=False,
        ),
        OntologyField(
            name="memory_type",
            category=FieldCategory.ENUM,
            description="Memory technology type",
            synonyms=["memory_type", "memoryType", "MemoryType", "mem", "memory_technology"],
            semantic_hints=["memory type", "NAND, HDD", "storage technology"],
            required=False,
        ),
        OntologyField(
            name="color",
            category=FieldCategory.ENUM,
            description="Product color",
            synonyms=["color", "colour", "Color", "Colour", "clr"],
            semantic_hints=["color", "colour", "what color"],
            required=False,
        ),
        OntologyField(
            name="form_factor",
            category=FieldCategory.ENUM,
            description="Physical form factor",
            synonyms=["form_factor", "formFactor", "FormFactor", "ff", "form"],
            semantic_hints=["form factor", "2.5\", 3.5\", M.2", "physical size"],
            required=False,
            examples=['2.5"', '3.5"', "M.2", "mSATA"],
        ),
    ],
)


def get_ontology(domain: str) -> Ontology:
    """Get the ontology for a domain."""
    if domain == "products":
        return PRODUCT_ONTOLOGY
    raise ValueError(f"Unknown domain: {domain}")
