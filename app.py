from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from marshmallow import Schema, fields, ValidationError, validate
import uuid


def code():
    return str(uuid.uuid4())


app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.String(36), primary_key=True, default=code)
    first_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    email = db.Column(db.String(100), nullable=False, unique=True)
    current_position = db.Column(db.String(100))
    company = db.Column(db.String(100))
    password = db.Column(db.String(100), nullable=False)
    timeline = db.relationship('Timeline', backref='user', lazy=True)


class Timeline(db.Model):
    __tablename__ = 'timeline'
    id = db.Column(db.String(36), primary_key=True, default=code)
    content = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.String(36), db.ForeignKey(
        'users.id'), nullable=False)


class UserSchema(Schema):
    id = fields.Str(dump_only=True)
    first_name = fields.Str()
    last_name = fields.Str()
    email = fields.Email(required=True)
    current_position = fields.Str()
    company = fields.Str()
    password = fields.Str(required=True, validate=validate.Length(min=8))


class TimelineSchema(Schema):
    id = fields.Str(dump_only=True)
    content = fields.Str(required=True)
    user_id = fields.Str()
    user_schema = UserSchema()


users_schema = UserSchema(many=True)
update_schema = UserSchema(partial=True)
timeline_schema = TimelineSchema()
timelines_schema = TimelineSchema(many=True)

# Create Users


@app.route('/users', methods=['POST'])
def create_user():
    data = request.get_json()
    if not data:
        return jsonify({'message': 'Data not found!'}), 404
    try:
        validated_data = users_schema.load(data)

    except ValidationError as err:
        return jsonify(err.messages), 400

    email = validated_data['email']

    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return jsonify({'message': 'Email already exists'}), 400

    user = User(
        first_name=validated_data.get('first_name'),
        last_name=validated_data.get('last_name'),
        email=validated_data['email'],
        current_position=validated_data.get('current_position'),
        company=validated_data.get('company'),
        password=validated_data['password']
    )
    db.session.add(user)
    db.session.commit()

    return jsonify({'message': 'Sign-up was successful',
                    'data': users_schema.dump(user)}), 201

# Update User


@app.route('/users/<string:user_id>', methods=['PATCH'])
def update_user(user_id):
    user = db.session.get(User, user_id)

    if not user:
        return jsonify({'message': 'User not found'}), 404
    data = request.get_json()
    if not data:
        return jsonify({'message': 'Data not found'}), 404
    try:
        validated_data = update_schema.load(data)

    except ValidationError as err:
        return jsonify(err.messages), 400

    if 'first_name' in validated_data:
        user.first_name = validated_data['first_name']

    if 'last_name' in validated_data:
        user.last_name = validated_data['last_name']

    if 'email' in validated_data:
        user.email = validated_data['email']

    if 'current_position' in validated_data:
        user.current_position = validated_data['current_position']

    if 'company' in validated_data:
        user.company = validated_data['company']

    if 'password' in validated_data:
        user.password = validated_data['password']

    db.session.commit()

    return jsonify({'message': 'User updated successfully',
                    'data': users_schema.dump(user)})

# Get a user


@app.route('/users/<string:user_id>', methods=['GET'])
def get_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'message': 'User not found!'}), 404
    return jsonify(users_schema.dump(user))

# Get all users


@app.route('/users', methods=['GET'])
def get_users():
    users = User.query.all()
    if not users:
        return jsonify({'message': 'Data not found!'}), 404
    return jsonify(users_schema.dump(users))

# Create a timeline


@app.route('/timelines/<string:user_id>', methods=['POST'])
def create_timeline(user_id):
    data = request.get_json()

    if not data:
        return jsonify({'message': 'Data not found!'}), 404

    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'message': 'User not found!'}), 404
    try:
        validated_data = timeline_schema.load(data)
    except ValidationError as err:
        return jsonify(err.messages), 400

    new_timeline = Timeline(
        content=validated_data['content'],
        user_id=user_id
    )
    db.session.add(new_timeline)
    db.session.commit()

    return jsonify({
        'message': 'Timeline created successfully',
        'data': timeline_schema.dump(new_timeline)}), 201

# Get timelines


@app.route('/timelines', methods=['GET'])
def get_timelines():
    timelines = Timeline.query.all()
    if not timelines:
        return jsonify({'message': 'Timeline not found!'}), 404
    return jsonify(
        timelines_schema.dump(timelines))

# Get a timeline


@app.route('/timelines/<string:timeline_id>', methods=['GET'])
def get_timeline(timeline_id):
    timeline = db.session.get(Timeline, timeline_id)
    if not timeline:
        return jsonify({'message': 'Timeline not found!'}), 404
    return jsonify(
        timeline_schema.dump(timeline))

# Delete a timeline


@app.route('/timelines/<string:timeline_id>', methods=['DELETE'])
def delete_timeline(timeline_id):
    timeline = db.session.get(Timeline, timeline_id)
    if not timeline:
        return jsonify({'message': 'Timeline not found!'}), 404

    db.session.delete(timeline)
    db.session.commit()
    return jsonify({'message': 'Timeline deleted successfully'})


if __name__ == '__main__':

    with app.app_context():
        db.create_all()
        print("Database Created")

        app.run(debug=True)
