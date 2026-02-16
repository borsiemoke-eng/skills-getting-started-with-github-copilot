"""Tests for the FastAPI application"""
import pytest
from fastapi.testclient import TestClient


class TestRootEndpoint:
    def test_root_redirect(self, client):
        """Test that root endpoint redirects to static/index.html"""
        response = client.get("/", follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == "/static/index.html"


class TestGetActivities:
    def test_get_activities_success(self, client, reset_participants):
        """Test getting all activities"""
        response = client.get("/activities")
        assert response.status_code == 200
        
        activities = response.json()
        
        # Check that all activities are present
        assert "Chess Club" in activities
        assert "Basketball" in activities
        assert "Soccer" in activities
        assert "Drama Club" in activities
        assert "Art Studio" in activities
        assert "Debate Team" in activities
        assert "Robotics Club" in activities
        assert "Programming Class" in activities
        assert "Gym Class" in activities
        
        # Check structure of an activity
        chess_club = activities["Chess Club"]
        assert "description" in chess_club
        assert "schedule" in chess_club
        assert "max_participants" in chess_club
        assert "participants" in chess_club
        assert isinstance(chess_club["participants"], list)

    def test_get_activities_participants_count(self, client, reset_participants):
        """Test that participants are correctly returned"""
        response = client.get("/activities")
        activities = response.json()
        
        # Verify initial participants
        assert activities["Chess Club"]["participants"] == ["michael@mergington.edu", "daniel@mergington.edu"]
        assert activities["Basketball"]["participants"] == ["james@mergington.edu"]


class TestSignup:
    def test_signup_success(self, client, reset_participants):
        """Test successful signup for an activity"""
        response = client.post(
            "/activities/Chess Club/signup",
            params={"email": "new_student@mergington.edu"}
        )
        
        assert response.status_code == 200
        result = response.json()
        assert "Signed up" in result["message"]
        assert "new_student@mergington.edu" in result["message"]
        
        # Verify the participant was added
        activities_response = client.get("/activities")
        activities = activities_response.json()
        assert "new_student@mergington.edu" in activities["Chess Club"]["participants"]

    def test_signup_activity_not_found(self, client, reset_participants):
        """Test signup for a non-existent activity"""
        response = client.post(
            "/activities/NonexistentActivity/signup",
            params={"email": "student@mergington.edu"}
        )
        
        assert response.status_code == 404
        result = response.json()
        assert result["detail"] == "Activity not found"

    def test_signup_already_registered(self, client, reset_participants):
        """Test signup when already registered"""
        # Try to signup an existing participant
        response = client.post(
            "/activities/Chess Club/signup",
            params={"email": "michael@mergington.edu"}
        )
        
        assert response.status_code == 400
        result = response.json()
        assert result["detail"] == "Student already signed up"

    def test_signup_multiple_students(self, client, reset_participants):
        """Test multiple students signing up"""
        emails = ["student1@mergington.edu", "student2@mergington.edu", "student3@mergington.edu"]
        
        for email in emails:
            response = client.post(
                "/activities/Art Studio/signup",
                params={"email": email}
            )
            assert response.status_code == 200
        
        # Verify all were added
        activities_response = client.get("/activities")
        activities = activities_response.json()
        
        for email in emails:
            assert email in activities["Art Studio"]["participants"]


class TestUnregister:
    def test_unregister_success(self, client, reset_participants):
        """Test successful unregistration from an activity"""
        # First verify the participant exists
        activities_response = client.get("/activities")
        activities = activities_response.json()
        assert "michael@mergington.edu" in activities["Chess Club"]["participants"]
        
        # Unregister
        response = client.post(
            "/activities/Chess Club/unregister",
            params={"email": "michael@mergington.edu"}
        )
        
        assert response.status_code == 200
        result = response.json()
        assert "Unregistered" in result["message"]
        
        # Verify they were removed
        activities_response = client.get("/activities")
        activities = activities_response.json()
        assert "michael@mergington.edu" not in activities["Chess Club"]["participants"]

    def test_unregister_activity_not_found(self, client, reset_participants):
        """Test unregister from non-existent activity"""
        response = client.post(
            "/activities/NonexistentActivity/unregister",
            params={"email": "student@mergington.edu"}
        )
        
        assert response.status_code == 404
        result = response.json()
        assert result["detail"] == "Activity not found"

    def test_unregister_not_registered(self, client, reset_participants):
        """Test unregister when not registered"""
        response = client.post(
            "/activities/Chess Club/unregister",
            params={"email": "not_registered@mergington.edu"}
        )
        
        assert response.status_code == 400
        result = response.json()
        assert result["detail"] == "Student not registered for this activity"

    def test_unregister_all_students_from_activity(self, client, reset_participants):
        """Test unregistering all students from an activity"""
        # Get all participants for Programming Class
        activities_response = client.get("/activities")
        activities = activities_response.json()
        participants = activities["Programming Class"]["participants"].copy()
        
        # Unregister all
        for email in participants:
            response = client.post(
                "/activities/Programming Class/unregister",
                params={"email": email}
            )
            assert response.status_code == 200
        
        # Verify all were removed
        activities_response = client.get("/activities")
        activities = activities_response.json()
        assert len(activities["Programming Class"]["participants"]) == 0


class TestSignupAndUnregister:
    def test_signup_then_unregister_cycle(self, client, reset_participants):
        """Test the full cycle of signup and unregister"""
        email = "cycle_test@mergington.edu"
        activity = "Soccer"
        
        # Verify not signed up
        activities_response = client.get("/activities")
        activities = activities_response.json()
        assert email not in activities[activity]["participants"]
        
        # Sign up
        signup_response = client.post(
            f"/activities/{activity}/signup",
            params={"email": email}
        )
        assert signup_response.status_code == 200
        
        # Verify signed up
        activities_response = client.get("/activities")
        activities = activities_response.json()
        assert email in activities[activity]["participants"]
        initial_count = len(activities[activity]["participants"])
        
        # Unregister
        unregister_response = client.post(
            f"/activities/{activity}/unregister",
            params={"email": email}
        )
        assert unregister_response.status_code == 200
        
        # Verify unregistered
        activities_response = client.get("/activities")
        activities = activities_response.json()
        assert email not in activities[activity]["participants"]
        assert len(activities[activity]["participants"]) == initial_count - 1
