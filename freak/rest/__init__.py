"""
REST API. Useful for alternate clients.


"""

from flask import Blueprint, abort, redirect, url_for
from flask_login import current_user, login_required
from flask_restx import Resource
from sqlalchemy import select
from suou import Snowflake

from suou.flask_restx import Api

from ..models import Post, User, db

rest_bp = Blueprint('rest', __name__, url_prefix='/v1')
rest = Api(rest_bp)

@rest.route('/nurupo')
class Nurupo(Resource):
    def get(self):
        return dict(nurupo='ga')

## TODO coverage of REST is still partial, but it's planned
## to get complete sooner or later

@rest.route('/user/@me')
class UserInfoMe(Resource):
    @login_required
    def get(self, user: User):
        return redirect(url_for('rest.UserInfo', user.id)), 302

@rest.route('/user/<b32l:id>')
class UserInfo(Resource):
    def get(self, id: int):
        ## TODO sanizize REST to make blocked users inaccessible
        u: User | None = db.session.execute(select(User).where(User.id == id)).scalar()
        if u is None:
            return dict(error='User not found'), 404
        uj = dict(
            id = f'{Snowflake(u.id):l}',
            username = u.username,
            display_name = u.display_name,
            joined_at = u.joined_at.isoformat('T'),
            karma = u.karma,
            age = u.age()
        )
        return dict(users={f'{Snowflake(id):l}': uj})

@rest.route('/user/@<username>')
class UserInfoName(Resource):
    def get(self, username: str):
        uid: User | None = db.session.execute(
            select(User.id).select_from(User).where(User.username == username)
        ).scalar()
        if uid is None:
            return dict(error='User not found'), 404
        return dict(id = uid), 302, dict(location = url_for('rest.user_info', id = uid))


@rest.route('/post/<b32l:id>')
class SinglePost(Resource):
    def get(self, id: int):
        p: Post | None = db.session.execute(select(Post).where(Post.id == id)).scalar()
        if p is None:
            return dict(error='Not found'), 404
        pj = dict(
            id = f'{Snowflake(p.id):l}',
            title = p.title,
            author = p.author.simple_info(),
            to = p.topic_or_user().handle(),
            created_at = p.created_at.isoformat('T')
        )

        if p.is_text_post():
            pj['content'] = p.text_content

        pj['comment_count'] = p.comment_count()
        pj['votes'] = p.upvotes()
        pj['my_vote'] = p.upvoted_by(current_user)

        return dict(posts={f'{Snowflake(id):l}': pj})
