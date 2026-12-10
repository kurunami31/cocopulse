from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from .forms import SignUpForm


class AuthLoginView(LoginView):
    """Sign in, rendered beside the sign-up form on one page.

    Both halves live in ``registration/auth.html`` so the tab can slide
    between them; the mode tells the template which pane opens first.
    """

    template_name = "registration/auth.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["signup_form"] = SignUpForm()
        context["mode"] = "login"
        return context


login_view = AuthLoginView.as_view()


def signup(request):
    """User registration with role and cooperative selection."""
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to CocoPulse Analytics, {user.username}!")
            return redirect("home")
    else:
        form = SignUpForm()

    return render(
        request,
        "registration/auth.html",
        {
            "form": form,
            "signup_form": form,
            "mode": "signup",
        },
    )