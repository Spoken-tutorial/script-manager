from rest_framework.permissions import SAFE_METHODS, IsAuthenticatedOrReadOnly
from .utils import get_roles
from .models import ScriptDetail, Script


def can_edit(domain, fid, lid, user):
    """Contributors and reviewers of this topic and language may change its scripts."""
    roles = get_roles(domain, fid, lid, user.username) or ()
    return any(role in roles for role in ('Contributor', 'Domain-Reviewer', 'Quality-Reviewer'))


def can_edit_script(script, user):
    return script.user == user or can_edit(script.domain, script.foss_id, script.language_id, user)


class ScriptOwnerPermission(IsAuthenticatedOrReadOnly):
    def has_permission(self, request, view):
        domain = view.kwargs['domain']
        fid = view.kwargs['fid']
        lid = view.kwargs['lid']
        tid = view.kwargs['tid']
        vid = view.kwargs['vid']
        # Everyone may read a published script. Changing it needs a login and a role, like a draft.
        if request.method in SAFE_METHODS and Script.objects.filter(domain=domain, foss_id=fid, language_id=lid, tutorial_id=tid, versionNo=vid, status=True).exists():
            return True
        return request.user.is_authenticated and can_edit(domain, fid, lid, request.user)

    def has_object_permission(self, request, view, obj):
        obj.user == request.user


class ScriptModifyPermission(IsAuthenticatedOrReadOnly):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS or not request.user.is_authenticated:
            return super().has_permission(request, view)
        line = ScriptDetail.objects.select_related('script').filter(pk=view.kwargs['script_detail_id']).first()
        # an unknown line is answered by the view itself
        return line is None or can_edit_script(line.script, request.user)


class PublishedScriptPermission(IsAuthenticatedOrReadOnly):
    def has_object_permission(self, request, view, obj):
        if request.user.is_authenticated:
            domain = view.kwargs['domain']
            fid = view.kwargs['fid']
            lid = view.kwargs['lid']
            return is_Contributor(domain, fid, lid, request.user.username) \
                or is_DomainReviewer(domain, fid, lid, request.user.username) \
                or is_QualityReviewer(domain, fid, lid, request.user.username)
        return False


class ReviewScriptPermission(IsAuthenticatedOrReadOnly):
    def has_object_permission(self, request, view, obj):
        if request.user.is_authenticated:
            domain = view.kwargs['domain']
            fid = view.kwargs['fid']
            lid = view.kwargs['lid']
            return is_DomainReviewer(domain, fid, lid, request.user.username) \
                or is_QualityReviewer(domain, fid, lid, request.user.username)
        return False


class CommentOwnerPermission(IsAuthenticatedOrReadOnly):
    def has_object_permission(self, request, view, obj):
        return request.user.is_authenticated


class CanCommentPermission(IsAuthenticatedOrReadOnly):
    def has_object_permission(self, request, view, obj):
        return not obj.script.status


class CanRevisePermission(IsAuthenticatedOrReadOnly):
    def has_object_permission(self, request, view, obj):
        return not obj.script.status and can_edit_script(obj.script, request.user)


def is_Contributor(domain, fid, lid, username):
    roles = get_roles(domain, fid, lid, username)
    return 'Contributor' in roles


def is_DomainReviewer(domain, fid, lid, username):
    roles = get_roles(domain, fid, lid, username)
    return 'Domain-Reviewer' in roles


def is_QualityReviewer(domain, fid, lid, username):
    roles = get_roles(domain, fid, lid, username)
    return 'Quality-Reviewer' in roles
