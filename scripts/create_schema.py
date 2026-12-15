from app import models
from app.database import engine


def main():
    models.Base.metadata.create_all(bind=engine)
    print("Database schema created successfully.")


if __name__ == "__main__":
    main()