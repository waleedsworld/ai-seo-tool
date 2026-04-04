"""Author CRUD API routes."""

from flask import Blueprint, request, jsonify
from models.author import Author
from agents.base_agent import LLMProvider
from utils.slug import generate_slug, ensure_unique_slug
import json

authors_bp = Blueprint("authors", __name__, url_prefix="/api/authors")


@authors_bp.route("", methods=["GET"])
def list_authors():
    result = Author.list_all(
        search=request.args.get("search"),
        page=int(request.args.get("page", 1)),
        per_page=int(request.args.get("per_page", 50)),
    )
    return jsonify(result)


@authors_bp.route("", methods=["POST"])
def create_author():
    data = request.get_json(force=True)
    if not data.get("name"):
        return jsonify({"error": "name is required"}), 400
    existing = Author.get_all_values("slug")
    data["slug"] = ensure_unique_slug(data["name"], existing)
    data["status"] = data.get("status", "active")
    author = Author.create(data)
    return jsonify(author), 201


@authors_bp.route("/<author_id>", methods=["GET"])
def get_author(author_id):
    author = Author.get_by_id(author_id)
    if not author:
        return jsonify({"error": "Author not found"}), 404
    return jsonify(author)


@authors_bp.route("/<author_id>", methods=["PUT"])
def update_author(author_id):
    data = request.get_json(force=True)
    author = Author.update(author_id, data)
    if not author:
        return jsonify({"error": "Author not found"}), 404
    return jsonify(author)


@authors_bp.route("/<author_id>", methods=["DELETE"])
def delete_author(author_id):
    if not Author.delete(author_id):
        return jsonify({"error": "Author not found"}), 404
    return jsonify({"deleted": True})


@authors_bp.route("/generate-bio", methods=["POST"])
def generate_bio():
    data = request.get_json(force=True)
    name = data.get("name", "")
    expertise = data.get("expertise", "")
    brand = data.get("brand", "")

    try:
        result = LLMProvider.call(
            prompt=f'Write a professional author bio (2-3 sentences) for {name}, '
                   f'an expert in {expertise}{f" at {brand}" if brand else ""}. '
                   f'Make it sound authoritative and trustworthy for SEO purposes.',
            system_prompt="You write professional author bios for blog posts.",
        )
        return jsonify({"bio": result["content"]})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

