"""DynamoDB integration tests via moto verifying GSI queries and conditional transitions."""

from app.models.recipe import ProcessingStatus, RecipeRecord, SupportedLanguage
from app.services.dynamodb_service import DynamoDBService


def test_dynamodb_crud_and_conditional_transitions(aws_resources):
    db = DynamoDBService(settings=aws_resources["settings"], table=aws_resources["table"])

    rec1 = RecipeRecord(
        recipe_id="rec001",
        owner_id="nani-kitchen",
        title="Gujarati Khichdi",
        source_language=SupportedLanguage.GUJARATI,
        status=ProcessingStatus.UPLOADING,
        created_at="2026-12-01T10:00:00+00:00",
        updated_at="2026-12-01T10:00:00+00:00",
    )
    rec2 = RecipeRecord(
        recipe_id="rec002",
        owner_id="nani-kitchen",
        title="Masala Chai",
        source_language=SupportedLanguage.HINDI,
        status=ProcessingStatus.READY,
        created_at="2026-12-02T10:00:00+00:00",
        updated_at="2026-12-02T10:00:00+00:00",
    )

    db.create_recipe(rec1)
    db.create_recipe(rec2)

    # Read by GSI1
    fetched = db.get_recipe("rec001")
    assert fetched is not None
    assert fetched.title == "Gujarati Khichdi"

    # List newest first by GSI2 without table scan
    listed = db.list_recipes("nani-kitchen")
    assert [item.recipe_id for item in listed] == ["rec002", "rec001"]

    # Conditional transition succeeds when expected status matches
    updated = db.transition_status(
        recipe_id="rec001",
        owner_id="nani-kitchen",
        to_status=ProcessingStatus.TRANSCRIBING,
        expected_statuses=[ProcessingStatus.UPLOADING],
    )
    assert updated is not None
    assert updated.status == ProcessingStatus.TRANSCRIBING

    # Duplicate worker attempting same transition is safely rejected
    duplicate = db.transition_status(
        recipe_id="rec001",
        owner_id="nani-kitchen",
        to_status=ProcessingStatus.TRANSCRIBING,
        expected_statuses=[ProcessingStatus.UPLOADING, ProcessingStatus.UPLOADED],
    )
    assert duplicate is None

    # Update arbitrary fields
    saved = db.save_recipe_fields("rec001", "nani-kitchen", {"title": "Vaghareli Khichdi"})
    assert saved.title == "Vaghareli Khichdi"

    # Delete
    assert db.delete_recipe("rec001", "nani-kitchen") is True
    assert db.get_recipe("rec001") is None
