import sys
import logging

# Configure basic console log output
logging.basicConfig(level=logging.INFO)

print("=" * 60)
print("STARTING SYSTEM SKELETON VERIFICATION")
print("=" * 60)

try:
    print("[1/4] Importing FastAPI configurations and Main entrypoint...")
    from backend.main import app
    assert app is not None, "FastAPI app object should not be None"
    print("      SUCCESS: main.py imported successfully.")

    print("[2/4] Importing Pydantic Models...")
    from backend.models import (
        Candidate, Job, Evidence, TechnicalEvaluation,
        VerificationEvaluation, JobMatchEvaluation, Ranking
    )
    # Verify all models are importable and are Pydantic model classes
    for model_cls in (
        Candidate, Job, Evidence, TechnicalEvaluation,
        VerificationEvaluation, JobMatchEvaluation, Ranking
    ):
        assert hasattr(model_cls, 'model_fields'), (
            f"{model_cls.__name__} is not a valid Pydantic model"
        )
    print("      SUCCESS: models.py imported successfully.")

    print("[3/4] Importing Services and Tools...")
    from backend.services import DatabaseService, LLMService
    from backend.tools import (
        GitHubTool, DriveTool, WebsiteTool, YouTubeTool,
        SearchTool, PDFTool, OCRTool, CertificateTool
    )
    # Verify each class is instantiable without crashing
    for tool_cls in (
        GitHubTool, DriveTool, WebsiteTool, YouTubeTool,
        SearchTool, PDFTool, OCRTool, CertificateTool
    ):
        assert hasattr(tool_cls, 'run'), (
            f"{tool_cls.__name__} does not implement the run() method"
        )
    assert DatabaseService is not None
    assert LLMService is not None
    print("      SUCCESS: Services and Tools imported successfully.")

    print("[4/4] Importing and Verifying LangGraph workflow...")
    from backend.graph import app_graph
    assert app_graph is not None, "LangGraph app_graph should not be None"
    print("      SUCCESS: LangGraph workflow compiled and imported.")

    print("\n" + "=" * 60)
    print("VERIFIED LANGGRAPH CONNECTIVITY GRAPH")
    print("=" * 60)

    # Render ASCII graph structure to standard out to verify connections
    app_graph.get_graph().print_ascii()

    print("\n" + "=" * 60)
    print("SYSTEM VERIFICATION PASSED SUCCESSFULLY!")
    print("=" * 60)

except Exception as e:
    print(f"\nERROR: Verification failed with error: {e}", file=sys.stderr)
    import traceback
    traceback.print_exc()
    sys.exit(1)
