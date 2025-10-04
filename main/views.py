from django.contrib import auth 
from django.contrib.auth.decorators import login_required
from django.contrib.auth import views as auth_views 
from django.db.models import Q 
from django.shortcuts import get_object_or_404, redirect, render  
from django.urls import reverse_lazy
from .forms import (
    FriendsSearchForm,
)
from django.views.generic.base import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic.list import ListView

from .forms import (
    SignUpForm,
    LoginForm,
    TalkForm,
    UsernameChangeForm,
    EmailChangeForm,
)
from .models import Talk, User

from django.db.models import Max
from django.db.models.functions import Greatest, Coalesce



def index(request):

    return render(request, "main/index.html")

class IndexView(TemplateView):
    template_name = "main/index.html"

def signup(request):
    if request.method == "GET":
        form = SignUpForm()
    elif request.method == "POST":
        form = SignUpForm(request.POST)

        if form.is_valid():
            form.save()

            username = form.cleaned_data["username"]
            password = form.cleaned_data["password1"]

            
            user = auth.authenticate(username=username, password=password)

            if user:
                auth.login(request, user)

            return redirect("index")

    context = {"form": form}
    return render(request, "main/signup.html", context)

class LoginView(auth_views.LoginView):
    authentication_form = LoginForm 
    template_name = "main/login.html"

@login_required
def friends(request):
    friends = User.objects.exclude(id=request.user.id).annotate(
        sent_talk__time__max=Max(
            "sent_talk__time",
            filter=Q(sent_talk__receiver=request.user)
        ),
        received_talk__time__max=Max(
            "received_talk__time",
            filter=Q(received_talk__sender=request.user),
        ),
        time_max=Greatest(
            "sent_talk__time__max",
            "received_talk__time__max"
        ), 
        last_talk_time=Coalesce(
            "time_max", "sent_talk__time__max", "received_talk__time__max"
        ),
    ).order_by("-last_talk_time").values("id", "username", "last_talk_time")

    context = {"friends": friends}
    return render(request, "main/friends.html", context)


@login_required
def friends(request):
    friends = User.objects.exclude(id=request.user.id)

    sorted_friends = []
    for friend in friends:
        talks = Talk.objects.filter(
            Q(sender=friend, receiver=request.user)
            | Q(sender=request.user, receiver=friend)
        ).order_by("-time")
        if talks:
            sorted_friends.append((friend, True, talks[0].time))
        else:
            sorted_friends.append((friend, False, None))

    sorted_friends.sort(key=lambda x: (x[1], x[2]), reverse=True)

    context = {"friends": sorted_friends}
    return render(request, "main/friends.html", context)



@login_required
def friends(request):
    friends = User.objects.exclude(id=request.user.id).annotate(
        sent_talk__time__max=Max(
            "sent_talk__time",
            filter=Q(sent_talk__receiver=request.user)
        ),
        received_talk__time__max=Max(
            "received_talk__time",
            filter=Q(received_talk__sender=request.user),
        ),
        time_max=Greatest(
            "sent_talk__time__max",
            "received_talk__time__max"
        ),
        last_talk_time=Coalesce(
            "time_max", "sent_talk__time__max", "received_talk__time__max"
        ),
    ).order_by("-last_talk_time").values("id", "username", "last_talk_time")

    context = {"friends": friends}
    return render(request, "main/friends.html", context)

# class FriendsView(LoginRequiredMixin, ListView):
#     template_name = "main/friends.html"
#     context_object_name = "friends"
#     paginate_by = 7

#     def get_queryset(self):
#         queryset = User.objects.exclude(id=self.request.user.id).annotate(
#             sent_talk__time__max=Max(
#                 "sent_talk__time",
#                 filter=Q(sent_talk__receiver=self.request.user)
#             ),
#             received_talk__time__max=Max(
#                 "received_talk__time",
#                 filter=Q(received_talk__sender=self.request.user),
#             ),
#             time_max=Greatest(
#                 "sent_talk__time__max",
#                 "received_talk__time__max"
#             ),
#             last_talk_time=Coalesce(
#                 "time_max", "sent_talk__time__max", "received_talk__time__max"
#             ),
#         ).order_by("-last_talk_time").values("id", "username", "last_talk_time")
#         return queryset

class FriendsView(LoginRequiredMixin, ListView):
    template_name = "main/friends.html"
    paginate_by = 7
    context_object_name = "friends"

    def get_queryset(self):
        queryset = User.objects.exclude(id=self.request.user.id).annotate(
            sent_talk__time__max=Max(
                "sent_talk__time",
                filter=Q(sent_talk__receiver=self.request.user),
            ),
            received_talk__time__max=Max(
                "receives_talk_talk__time",
                filter=Q(receives_talk_talk__sender=self.request.user),
            ),
            time_max=Greatest(
                "sent_talk__time__max", "received_talk__time__max"
            ),
            last_talk_time=Coalesce(
                "time_max",
                "sent_talk__time__max",
                "received_talk__time__max",
            ),
        ).order_by("-last_talk_time").values("id", "username", "last_talk_time")
        
        form = FriendsSearchForm(self.request.GET)
        if form.is_valid():
            keyword = form.cleaned_data["keyword"]
            if keyword:
                queryset = queryset.filter(username__icontains=keyword)
        
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        form = FriendsSearchForm(self.request.GET)
        if form.is_valid():
            context["keyword"] = form.cleaned_data["keyword"]

        context["form"] = form
        return context    

@login_required
def settings(request):
    return render(request, "main/settings.html")

@login_required
def talk_room(request, user_id):
    friend = get_object_or_404(User, id=user_id)

    talks = Talk.objects.filter(
        Q(sender=request.user, receiver=friend)
        | Q(sender=friend, receiver=request.user)
    ).order_by("time")

    if request.method == "GET":
        form = TalkForm()
    elif request.method == "POST":
        
        form = TalkForm(request.POST)
        if form.is_valid():
            new_talk = form.save(commit=False)
            new_talk.sender = request.user
            new_talk.receiver = friend
            new_talk.save()
            return redirect("talk_room", user_id)

    context = {
        "form": form,
        "friend": friend,
        "talks": talks,
    }
    return render(request, "main/talk_room.html", context)

@login_required
def username_change(request):
    if request.method == "GET":
        form = UsernameChangeForm(instance=request.user)
    elif request.method == "POST":
        form = UsernameChangeForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("username_change_done")

    context = {"form": form}
    return render(request, "main/username_change.html", context)


@login_required
def username_change_done(request):
    return render(request, "main/username_change_done.html")


@login_required
def email_change(request):
    if request.method == "GET":
        form = EmailChangeForm(instance=request.user)
    elif request.method == "POST":
        form = EmailChangeForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("email_change_done")

    context = {"form": form}
    return render(request, "main/email_change.html", context)


@login_required
def email_change_done(request):
    return render(request, "main/email_change_done.html")

class PasswordChangeView(auth_views.PasswordChangeView):
    """Django 組み込みパスワード変更ビュー

    template_name : 表示するテンプレート
    success_url : 処理が成功した時のリダイレクト先
    """

    template_name = "main/password_change.html"
    success_url = reverse_lazy("password_change_done")


class PasswordChangeDoneView(auth_views.PasswordChangeDoneView):
    """Django 標準パスワード変更ビュー"""

    template_name = "main/password_change_done.html"

class LogoutView(auth_views.LogoutView):
    pass