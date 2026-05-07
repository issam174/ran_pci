from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import SiteRadio
from ml.pci_suggester import suggest_multi_pci

from django.contrib.auth import logout

from django.http import JsonResponse

from django.contrib.auth import authenticate, login
from django.shortcuts import  get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.paginator import Paginator
import json
from django.db.models import Q
from ml.services import get_ml_kpis
import pandas as pd
from .models import AlarmPCI
from ml.utils import predict_pci
from django.http import HttpResponse


from .models import AlarmPCI
from .forms.alarm_forms import AlarmUploadForm
from django.utils.timezone import make_naive



def export_dashboard_excel(request):

    # ================= ALARMS =================
    alarms = AlarmPCI.objects.all()

    alarm_search = request.GET.get("alarm_search", "")
    if alarm_search:
        alarms = alarms.filter(
            Q(site_name__icontains=alarm_search) |
            Q(alarme__icontains=alarm_search)
        )

    alarms_data = []
    for a in alarms:
        alarms_data.append({
            "site_name": a.site_name,
            "alarme": a.alarme,
            "created_at": make_naive(a.created_at) if a.created_at else None
        })

    # ================= ML CONFLICTS =================
    ml_conflicts = SiteRadio.objects.filter(
        Q(ml_result__icontains="collision") |
        Q(ml_result__icontains="confusion")
    )

    ml_search = request.GET.get("ml_search", "")
    if ml_search:
        ml_conflicts = ml_conflicts.filter(
            Q(site_name__icontains=ml_search) |
            Q(cell_name__icontains=ml_search) |
            Q(ml_result__icontains=ml_search)
        )

    ml_data = list(
        ml_conflicts.values(
            "site_name",
            "cell_name",
            "pci",
            "dlnarfcn",
            "azimuth",
            "ml_result"
        )
    )

    # ================= EXCEL =================
    file_name = "ran_pci_dashboard.xlsx"

    with pd.ExcelWriter(file_name, engine="openpyxl") as writer:

        pd.DataFrame(alarms_data).to_excel(
            writer,
            sheet_name="Alarms",
            index=False
        )

        pd.DataFrame(ml_data).to_excel(
            writer,
            sheet_name="ML_Conflicts",
            index=False
        )

    # ================= RESPONSE =================
    with open(file_name, "rb") as f:
        response = HttpResponse(
            f.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = 'attachment; filename="ran_pci_dashboard.xlsx"'
        return response





def upload_alarm(request):
    if request.method == "POST":
        form = AlarmUploadForm(request.POST, request.FILES)

        if form.is_valid():
            file = request.FILES["file"]

            df = pd.read_excel(file)

            df.columns = df.columns.str.strip().str.lower()

            # vider anciennes alarmes
            AlarmPCI.objects.all().delete()

            rows = []
            for _, row in df.iterrows():
                rows.append(
                    AlarmPCI(
                        site_name=str(row["site_name"]).strip()[:8],
                        alarme=str(row["alarme"]).strip()
                    )
                )

            AlarmPCI.objects.bulk_create(rows)

            return redirect("home")

    else:
        form = AlarmUploadForm()

    return render(request, "core/upload_alarm.html", {"form": form})




@login_required
def site_list(request):

    query = request.GET.get("q", "")

    sites = SiteRadio.objects.all().order_by("id")

    if query:
        sites = sites.filter(
            Q(site_name__icontains=query) |
            Q(cell_name__icontains=query) |
            Q(pci__icontains=query) |
            Q(dlnarfcn__icontains=query)
        )

    paginator = Paginator(sites, 50)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(request, "core/sites/list.html", {
        "page_obj": page_obj,
        "query": query,
    })

@login_required
def site_detail(request, site_name):

    cells = SiteRadio.objects.filter(site_name=site_name)

    enriched = []

    for c in cells:
        enriched.append({
            "cell_name": c.cell_name,
            "pci": c.pci,
            "pci_mod3": c.pci_mod3,
            "dlnarfcn": c.dlnarfcn,
            "azimuth": c.azimuth,
            "ml_status": c.ml_result
        })

    return render(request, "core/sites/detail.html", {
        "cells": enriched,
        "site_name": site_name,
    })

@login_required
def map_view(request):

    sites = SiteRadio.objects.all().order_by("site_name")

    # récupérer les sites alarmés
    alarmed_sites = set(
        AlarmPCI.objects.values_list("site_name", flat=True)
    )

    grouped = {}

    for s in sites:

        if s.x is None or s.y is None:
            continue

        site_key = str(s.site_name)[:8]

        if s.site_name not in grouped:
            grouped[s.site_name] = {
                "site_name": str(s.site_name),
                "lat": float(s.y),
                "lon": float(s.x),

                # nouveau champ
                "is_alarm": site_key in alarmed_sites,

                "cells": []
            }

        grouped[s.site_name]["cells"].append({
            "cell_name": str(s.cell_name),
            "pci": s.pci,
            "pci_mod3": s.pci_mod3,
            "dlnarfcn": s.dlnarfcn,
            "azimuth": s.azimuth,
            "ml_status": s.ml_result
        })

    return render(request, "core/map.html", {
        "sites_json": json.dumps(list(grouped.values()))
    })

# ADD
def user_create(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")

        if username and password:
            User.objects.create_user(
                username=username,
                email=email,
                password=password
            )
            messages.success(request, "User created successfully")
            return redirect("user_list")

    return render(request, "core/users/form.html", {
        "edit_user": None
    })


# EDIT
def user_update(request, pk):
    edit_user = get_object_or_404(User, pk=pk)

    if request.method == "POST":
        edit_user.username = request.POST.get("username")
        edit_user.email = request.POST.get("email")

        password = request.POST.get("password")
        if password:
            edit_user.set_password(password)

        edit_user.save()
        return redirect("user_list")

    return render(request, "core/users/form.html", {
        "edit_user": edit_user
    })


# DELETE
def user_delete(request, pk):
    user = get_object_or_404(User, pk=pk)

    if request.method == "POST":
        user.delete()
        return redirect("user_list")

    return render(request, "core/users/confirm_delete.html", {"user": user})

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)
            return redirect('home')

    return render(request, "core/login.html")

def import_excel(request):
    if request.method == "POST" and request.FILES.get("file"):

        import pandas as pd  # ou openpyxl si tu utilises CSV

        file = request.FILES["file"]
        df = pd.read_excel(file)

        # 🔥 ICI TU METS LA NORMALISATION
        df.columns = df.columns.str.strip().str.lower()

        print("COLUMNS:", df.columns.tolist())  # DEBUG

        for _, row in df.iterrows():

            # 🔥 ICI TON DEBUG IMPORTANT
            print(row.to_dict())

            SiteRadio.objects.create(
                site_name=row.get('site_name'),
                cell_name=row.get('cell_name'),
                pci=row.get('pci'),
                dlnarfcn=row.get('dlnarfcn'),
                x=row.get('x'),
                y=row.get('y'),
                azimuth=row.get('azimuth'),
            )

        return redirect("site_list")

    return render(request, "core/import.html")


def logout_view(request):
    logout(request)
    return redirect('login')

# ---------------- HOME ----------------
def home(request):

    # ================= KPI =================
    kpis = get_ml_kpis()

    # ================= ALARMS =================
    alarms = AlarmPCI.objects.all()

    alarm_search = request.GET.get("alarm_search", "")
    if alarm_search:
        alarms = alarms.filter(
            Q(site_name__icontains=alarm_search) |
            Q(alarme__icontains=alarm_search)
        )

    alarm_sort = request.GET.get("alarm_sort", "-id")
    if alarm_sort in ["site_name", "-site_name", "alarme", "-alarme", "id", "-id"]:
        alarms = alarms.order_by(alarm_sort)

    # ================= ML CONFLICTS =================
    ml_conflicts = SiteRadio.objects.filter(
        Q(ml_result__icontains="collision") |
        Q(ml_result__icontains="confusion")
    )

    ml_search = request.GET.get("ml_search", "")
    if ml_search:
        ml_conflicts = ml_conflicts.filter(
            Q(site_name__icontains=ml_search) |
            Q(cell_name__icontains=ml_search) |
            Q(ml_result__icontains=ml_search)
        )

    ml_sort = request.GET.get("ml_sort", "site_name")
    if ml_sort in ["site_name", "-site_name", "pci", "-pci"]:
        ml_conflicts = ml_conflicts.order_by(ml_sort)

    # ================= RETURN =================
    return render(request, "core/home.html", {
        "kpis": kpis,
        "alarms": alarms,
        "ml_conflicts": ml_conflicts,
        "alarm_search": alarm_search,
        "ml_search": ml_search,
    })



@login_required
def site_create(request):

    if request.method == "POST":

        # 1. créer objet temporaire
        new_site = {
            "site_name": request.POST.get("site_name"),
            "cell_name": request.POST.get("cell_name"),
            "dlnarfcn": request.POST.get("dlnarfcn"),
            "x": float(request.POST.get("x")),
            "y": float(request.POST.get("y")),
            "azimuth": request.POST.get("azimuth"),
        }

        # 2. charger dataset existant
        df = pd.DataFrame(list(SiteRadio.objects.all().values('pci','x','y')))

        # 3. assign PCI auto
        pci = assign_pci(df, new_site)

        # 4. sauvegarder
        SiteRadio.objects.create(
            pci=pci,
            **new_site
        )

        return redirect("site_list")

    return render(request, "core/sites/form.html")


# ---------------- UPDATE SITE ----------------
@login_required
def site_update(request, pk):
    site = SiteRadio.objects.get(id=pk)

    if request.method == "POST":
        site.site_name = request.POST.get("site_name")
        site.cell_name = request.POST.get("cell_name")
        site.pci = request.POST.get("pci")
        site.dlnarfcn = request.POST.get("dlnarfcn")
        site.x = request.POST.get("x")
        site.y = request.POST.get("y")
        site.azimuth = request.POST.get("azimuth")
        site.save()
        return redirect("site_list")

    return render(request, "core/sites/form.html", {"site": site})


# ---------------- DELETE SITE ----------------
@login_required
def site_delete(request, pk):
    SiteRadio.objects.get(id=pk).delete()
    return redirect("site_list")




def user_list(request):
    users = User.objects.all()
    return render(request, "core/users/list.html", {"users": users})

@login_required
def get_new_pci(request):

    x = request.GET.get("x")
    y = request.GET.get("y")
    freq = request.GET.get("dlnarfcn")
    sectors = request.GET.get("sectors", 3)

    # validation
    if not x or not y or not freq:
        return JsonResponse({
            "error": "Veuillez remplir x, y et dlnarfcn"
        }, status=400)

    try:
        x = float(x.replace(",", "."))
        y = float(y.replace(",", "."))
        freq = int(freq)
        sectors = int(sectors)

    except Exception as e:
        return JsonResponse({
            "error": str(e)
        }, status=400)

    df = pd.DataFrame(
        list(
            SiteRadio.objects.all().values(
                "pci",
                "x",
                "y",
                "dlnarfcn"
            )
        )
    )

    new_site = {
        "x": x,
        "y": y,
        "dlnarfcn": freq
    }

    suggested = suggest_multi_pci(
        df,
        new_site,
        nb_sectors=sectors
    )

    return JsonResponse({
        "suggested_pci": suggested
    })
@login_required
def pci_page(request):
    return render(request, "core/get_new_pci.html")