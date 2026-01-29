"""
Document Processor Engine
Handles file upload, text extraction, and processing
"""

import os
import hashlib
from datetime import datetime
from typing import Dict, Optional, List
from pathlib import Path

from .extractors import ExtractorFactory


class DocumentProcessorEngine:
    """
    Core engine for document processing.
    Extracts text from uploaded files and prepares for classification.
    """

    def __init__(self, config: Dict, upload_dir: str = "data/uploads"):
        self.config = config
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def process_file(self, file_path: str, country: str, metadata: Dict = None) -> Dict:
        """
        Process uploaded file: extract text and prepare for classification

        Returns:
            {
                "success": bool,
                "text": str,
                "file_info": dict,
                "metadata": dict,
                "error": str or None
            }
        """
        try:
            # Validate file
            if not os.path.exists(file_path):
                return {
                    "success": False,
                    "text": "",
                    "file_info": {},
                    "metadata": {},
                    "error": "File not found"
                }

            # Check if format is supported
            if not ExtractorFactory.is_supported(file_path):
                ext = Path(file_path).suffix
                return {
                    "success": False,
                    "text": "",
                    "file_info": {},
                    "metadata": {},
                    "error": f"Unsupported file format: {ext}. Supported: {', '.join(ExtractorFactory.get_supported_formats())}"
                }

            # Get file info
            file_info = self._get_file_info(file_path)

            # Extract text
            extractor = ExtractorFactory.get_extractor(file_path)
            extraction_result = extractor.extract(file_path)

            if extraction_result["error"]:
                return {
                    "success": False,
                    "text": extraction_result["text"],
                    "file_info": file_info,
                    "metadata": extraction_result["metadata"],
                    "error": extraction_result["error"]
                }

            # Prepare metadata
            full_metadata = {
                "country": country,
                "source_type": "manual_upload",
                "uploaded_at": datetime.utcnow().isoformat(),
                "file_info": file_info,
                "extraction_metadata": extraction_result["metadata"],
                **(metadata or {})
            }

            return {
                "success": True,
                "text": extraction_result["text"],
                "file_info": file_info,
                "metadata": full_metadata,
                "error": None
            }

        except Exception as e:
            return {
                "success": False,
                "text": "",
                "file_info": {},
                "metadata": {},
                "error": f"Processing failed: {str(e)}"
            }

    def process_batch(self, files: List[Dict]) -> Dict:
        """
        Process multiple files

        Args:
            files: List of {"path": str, "country": str, "metadata": dict}

        Returns:
            {
                "processed": int,
                "failed": int,
                "results": List[Dict]
            }
        """
        results = []
        processed = 0
        failed = 0

        for file_info in files:
            result = self.process_file(
                file_path=file_info["path"],
                country=file_info["country"],
                metadata=file_info.get("metadata")
            )

            results.append({
                "file": file_info["path"],
                **result
            })

            if result["success"]:
                processed += 1
            else:
                failed += 1

        return {
            "processed": processed,
            "failed": failed,
            "results": results
        }

    def save_uploaded_file(self, file_bytes: bytes, filename: str, country: str) -> str:
        """
        Save uploaded file to disk

        Returns:
            File path
        """
        # Validate input
        if not file_bytes:
            raise ValueError("File bytes are empty")
        
        if not filename:
            raise ValueError("Filename is required")
            
        # Create country subdirectory
        country_dir = self.upload_dir / country
        country_dir.mkdir(exist_ok=True)

        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")  # Include microseconds for uniqueness
        file_hash = hashlib.md5(file_bytes).hexdigest()[:8]
        safe_filename = Path(filename).name  # Remove any directory parts

        unique_filename = f"{timestamp}_{file_hash}_{safe_filename}"
        file_path = country_dir / unique_filename

        # Save file with error handling
        try:
            with open(file_path, 'wb') as f:
                f.write(file_bytes)
            
            # Verify file was written correctly
            if not file_path.exists():
                raise IOError(f"File was not created: {file_path}")
                
            written_size = file_path.stat().st_size
            if written_size != len(file_bytes):
                raise IOError(f"File size mismatch: expected {len(file_bytes)}, got {written_size}")
                
        except Exception as e:
            # Clean up partial file if it exists
            if file_path.exists():
                file_path.unlink()
            raise IOError(f"Failed to save file {filename}: {str(e)}")

        return str(file_path)

    def _get_file_info(self, file_path: str) -> Dict:
        """Get file metadata"""
        path = Path(file_path)
        stat = path.stat()

        return {
            "filename": path.name,
            "extension": path.suffix,
            "size_bytes": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat()
        }

    def get_upload_stats(self) -> Dict:
        """Get statistics about uploaded files"""
        stats = {
            "total_files": 0,
            "total_size_mb": 0,
            "by_country": {},
            "by_format": {}
        }

        if not self.upload_dir.exists():
            return stats

        for country_dir in self.upload_dir.iterdir():
            if country_dir.is_dir():
                country = country_dir.name
                stats["by_country"][country] = {"count": 0, "size_mb": 0}

                for file_path in country_dir.iterdir():
                    if file_path.is_file():
                        size_mb = file_path.stat().st_size / (1024 * 1024)
                        ext = file_path.suffix.lower()

                        # Overall stats
                        stats["total_files"] += 1
                        stats["total_size_mb"] += size_mb

                        # Country stats
                        stats["by_country"][country]["count"] += 1
                        stats["by_country"][country]["size_mb"] += size_mb

                        # Format stats
                        if ext not in stats["by_format"]:
                            stats["by_format"][ext] = {"count": 0, "size_mb": 0}
                        stats["by_format"][ext]["count"] += 1
                        stats["by_format"][ext]["size_mb"] += size_mb

        # Round sizes
        stats["total_size_mb"] = round(stats["total_size_mb"], 2)
        for country in stats["by_country"]:
            stats["by_country"][country]["size_mb"] = round(
                stats["by_country"][country]["size_mb"], 2
            )
        for fmt in stats["by_format"]:
            stats["by_format"][fmt]["size_mb"] = round(
                stats["by_format"][fmt]["size_mb"], 2
            )

        return stats

    def get_supported_formats(self) -> List[str]:
        """Get list of supported file formats"""
        return ExtractorFactory.get_supported_formats()

    def cleanup_old_files(self, days: int = 30) -> int:
        """Delete files older than specified days"""
        if not self.upload_dir.exists():
            return 0

        cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)
        deleted = 0

        for country_dir in self.upload_dir.iterdir():
            if country_dir.is_dir():
                for file_path in country_dir.iterdir():
                    if file_path.is_file():
                        if file_path.stat().st_mtime < cutoff:
                            file_path.unlink()
                            deleted += 1

        return deleted
