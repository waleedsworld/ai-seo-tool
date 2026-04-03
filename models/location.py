from models.base_model import BaseModel


class Location(BaseModel):
    CSV_FILE = "locations.csv"
    COLUMNS = [
        "id", "name", "slug", "emirate", "city", "area",
        "district", "landmarks", "lat", "lng",
        "local_keywords", "nearby_areas", "population",
        "description", "local_attractions",
        "geo_region", "geo_placename",
        "status", "created_at", "updated_at",
    ]
    SEARCHABLE = ["name", "emirate", "city", "area", "landmarks", "local_keywords"]
    SORTABLE = ["name", "emirate", "city", "created_at"]

    @classmethod
    def get_by_emirate(cls, emirate):
        return cls.get_by_field("emirate", emirate)

    @classmethod
    def get_emirates(cls):
        """Get all unique emirates with their locations."""
        df = cls._read()
        emirates = df["emirate"].dropna().unique().tolist()
        result = []
        for em in sorted(emirates):
            locs = df[df["emirate"].str.lower() == em.lower()].to_dict("records")
            result.append({"emirate": em, "locations": locs, "count": len(locs)})
        return result


