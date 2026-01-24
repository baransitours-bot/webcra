"""
Document Processor Service Interfaces
"""

from typing import Dict, Optional, Callable, List
from .engine import DocumentProcessorEngine
from shared.database import Database


class DocumentProcessorService:
    """Clean service API for document processing"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.engine = DocumentProcessorEngine(self.config)
        self.db = Database()

    def process_file(self, file_path: str, country: str, metadata: Dict = None) -> Dict:
        """
        Process a single file and save to database as crawled page

        Returns:
            {
                "success": bool,
                "page_id": int or None,
                "text_length": int,
                "error": str or None
            }
        """
        # Extract text from file
        result = self.engine.process_file(file_path, country, metadata)

        if not result["success"]:
            return {
                "success": False,
                "page_id": None,
                "text_length": 0,
                "error": result["error"]
            }

        # Save as crawled page
        try:
            page_id = self.db.save_crawled_page(
                url=f"manual_upload://{result['file_info']['filename']}",
                country=country,
                title=result['file_info']['filename'],
                content=result['text'],
                metadata=result['metadata']
            )

            return {
                "success": True,
                "page_id": page_id,
                "text_length": len(result['text']),
                "file_info": result['file_info'],
                "metadata": result['metadata'],
                "extracted_text": result['text'],
                "error": None
            }

        except Exception as e:
            return {
                "success": False,
                "page_id": None,
                "text_length": len(result.get('text', '')),
                "extracted_text": result.get('text', ''),
                "metadata": result.get('metadata', {}),
                "error": f"Database save failed: {str(e)}"
            }

    def process_batch(self, files: List[Dict]) -> Dict:
        """
        Process multiple files

        Args:
            files: List of {"path": str, "country": str, "metadata": dict}

        Returns:
            {
                "total": int,
                "processed": int,
                "failed": int,
                "results": List[Dict]
            }
        """
        results = []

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

        processed = sum(1 for r in results if r["success"])
        failed = sum(1 for r in results if not r["success"])

        return {
            "total": len(files),
            "processed": processed,
            "failed": failed,
            "results": results
        }

    def save_uploaded_file(self, file_bytes: bytes, filename: str, country: str) -> str:
        """Save uploaded file and return path"""
        return self.engine.save_uploaded_file(file_bytes, filename, country)

    def get_stats(self) -> Dict:
        """Get upload statistics"""
        return self.engine.get_upload_stats()

    def get_supported_formats(self) -> List[str]:
        """Get supported file formats"""
        return self.engine.get_supported_formats()

    def cleanup_old_files(self, days: int = 30) -> int:
        """Delete old uploaded files"""
        return self.engine.cleanup_old_files(days)


class DocumentProcessorController:
    """UI-facing controller with callbacks"""

    def __init__(self):
        self.service = DocumentProcessorService()

    def process_with_progress(
        self,
        files: List[Dict],
        on_start: Optional[Callable] = None,
        on_file_complete: Optional[Callable[[str, bool, Dict]]] = None,
        on_complete: Optional[Callable[[Dict]]] = None,
        on_error: Optional[Callable[[str]]] = None
    ) -> Dict:
        """
        Process files with progress callbacks

        Args:
            files: List of file info dicts
            on_start: Called at start
            on_file_complete: Called after each file (filename, success, result)
            on_complete: Called when all done
            on_error: Called on error

        Returns:
            Processing summary
        """
        try:
            if on_start:
                on_start()

            results = []

            for file_info in files:
                result = self.service.process_file(
                    file_path=file_info["path"],
                    country=file_info["country"],
                    metadata=file_info.get("metadata")
                )

                results.append({
                    "file": file_info["path"],
                    **result
                })

                if on_file_complete:
                    on_file_complete(
                        file_info["path"],
                        result["success"],
                        result
                    )

            processed = sum(1 for r in results if r["success"])
            failed = sum(1 for r in results if not r["success"])

            summary = {
                "total": len(files),
                "processed": processed,
                "failed": failed,
                "results": results
            }

            if on_complete:
                on_complete(summary)

            return summary

        except Exception as e:
            if on_error:
                on_error(str(e))
            return {
                "total": len(files),
                "processed": 0,
                "failed": len(files),
                "error": str(e)
            }

    def upload_and_process(
        self,
        file_bytes: bytes,
        filename: str,
        country: str,
        metadata: Dict = None,
        auto_process: bool = True
    ) -> Dict:
        """
        Upload file and optionally process immediately

        Returns:
            {
                "uploaded": bool,
                "file_path": str,
                "processed": bool,
                "result": Dict or None
            }
        """
        try:
            # Save file
            file_path = self.service.save_uploaded_file(file_bytes, filename, country)

            if not auto_process:
                return {
                    "uploaded": True,
                    "file_path": file_path,
                    "processed": False,
                    "result": None
                }

            # Process file
            result = self.service.process_file(file_path, country, metadata)

            return {
                "uploaded": True,
                "file_path": file_path,
                "processed": True,
                "result": result
            }

        except Exception as e:
            return {
                "uploaded": False,
                "file_path": None,
                "processed": False,
                "error": str(e)
            }
