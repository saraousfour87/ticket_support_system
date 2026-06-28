from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count
from django.contrib.auth.models import User, Group
from .models import Ticket

@login_required
def ticket_list(request):
    if request.user.is_superuser:
        tickets = Ticket.objects.all()
    else:
        tickets = Ticket.objects.filter(created_by=request.user)
    return render(request, 'tickets/ticket_list.html', {'tickets': tickets})

@login_required
def ticket_create(request):
    if request.method == 'POST':
        ticket = Ticket.objects.create(
            title=request.POST['title'],
            description=request.POST['description'],
            category=request.POST['category'],
            priority=request.POST['priority'],
            created_by=request.user,
            attachment=request.FILES.get('attachment')
        )
        messages.success(request, 'Ticket créé avec succès !')
        return redirect('ticket_detail', pk=ticket.pk)
    return render(request, 'tickets/ticket_create.html')

@login_required
def ticket_detail(request, pk):
    from django.contrib.auth.models import User
    ticket = get_object_or_404(Ticket, pk=pk)
    
    if request.method == 'POST':
        if request.POST.get('status'):
            ticket.status = request.POST['status']
        
        if request.POST.get('assigned_to'):
            agent_id = request.POST['assigned_to']
            if agent_id:
                ticket.assigned_to = User.objects.get(id=agent_id)
                if ticket.status == 'open':
                    ticket.status = 'in_progress'
            else:
                ticket.assigned_to = None
        
        ticket.save()
        messages.success(request, 'Ticket mis à jour avec succès')
        return redirect('agent_dashboard')
    
    agents = User.objects.filter(groups__name='agents')
    return render(request, 'tickets/ticket_detail.html', {
        'ticket': ticket,
        'agents': agents
    })

@login_required
def ticket_update(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    if request.method == 'POST':
        ticket.status = request.POST['status']
        ticket.save()
        messages.success(request, 'Ticket mis à jour !')
        return redirect('ticket_detail', pk=ticket.pk)
    return render(request, 'tickets/ticket_update.html', {'ticket': ticket})

@login_required
def ticket_delete(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    ticket.delete()
    messages.success(request, 'Ticket supprimé !')
    return redirect('ticket_list')

def home(request):
    from django.contrib.auth.models import User
    context = {
        'total_tickets': Ticket.objects.count(),
        'resolved_tickets': Ticket.objects.filter(status='resolved').count(),
        'open_tickets': Ticket.objects.filter(status='open').count(),
        'recent_tickets': Ticket.objects.all().order_by('-created_at')[:5],
        'agents_count': User.objects.filter(groups__name='agents').count(),
        'avg_time': 24,
    }
    return render(request, 'tickets/home.html', context)

def admin_dashboard(request):
    from django.contrib.auth.models import User
    from django.db.models import Count
    
    if not request.user.is_superuser:
        return redirect('/tickets/')
    
    total_tickets_count = Ticket.objects.count()
    
    top_creators = User.objects.annotate(
        ticket_count=Count('created_tickets')
    ).filter(ticket_count__gt=0).order_by('-ticket_count')[:10]
    
    context = {
        'total_tickets': total_tickets_count,
        'status_open': Ticket.objects.filter(status='open').count(),
        'status_progress': Ticket.objects.filter(status='in_progress').count(),
        'status_resolved': Ticket.objects.filter(status='resolved').count(),
        'status_closed': Ticket.objects.filter(status='closed').count(),
        'priority_low': Ticket.objects.filter(priority='low').count(),
        'priority_medium': Ticket.objects.filter(priority='medium').count(),
        'priority_high': Ticket.objects.filter(priority='high').count(),
        'latest_tickets': Ticket.objects.all().order_by('-created_at')[:10],
        'top_creators': top_creators,
    }
    
    return render(request, 'tickets/admin_dashboard.html', context)

def agent_dashboard(request):
    context = {
        'unassigned_count': Ticket.objects.filter(assigned_to__isnull=True).exclude(status='closed').count(),
        'assigned_count': Ticket.objects.filter(assigned_to=request.user, status='in_progress').count(),
        'resolved_count': Ticket.objects.filter(assigned_to=request.user, status='resolved').count(),
        'closed_count': Ticket.objects.filter(assigned_to=request.user, status='closed').count(),
        'unassigned_tickets': Ticket.objects.filter(assigned_to__isnull=True).exclude(status='closed')[:10],
        'my_assigned_tickets': Ticket.objects.filter(assigned_to=request.user).order_by('-created_at')[:10],
    }
    return render(request, 'tickets/agent_dashboard.html', context)

def user_dashboard(request):
    context = {
        'my_tickets_count': Ticket.objects.filter(created_by=request.user).count(),
        'resolved_count': Ticket.objects.filter(created_by=request.user, status='resolved').count(),
        'open_count': Ticket.objects.filter(created_by=request.user, status='open').count(),
        'recent_my_tickets': Ticket.objects.filter(created_by=request.user).order_by('-created_at')[:10],
    }
    return render(request, 'tickets/user_dashboard.html', context)

@login_required
def manage_agents(request):
    if not request.user.is_superuser:
        return redirect('/tickets/')
    
    if request.method == 'POST':
        if request.POST.get('add_agent'):
            username = request.POST.get('username')
            email = request.POST.get('email')
            password = request.POST.get('password')
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(username=username, email=email, password=password)
                agents_group = Group.objects.get(name='agents')
                user.groups.add(agents_group)
                messages.success(request, f'Agent {username} ajouté avec succès')
            else:
                messages.error(request, f'Agent {username} existe déjà')
        
        if request.POST.get('delete_agent'):
            agent_id = request.POST.get('agent_id')
            user = User.objects.get(id=agent_id)
            username = user.username
            user.delete()
            messages.success(request, f'Agent {username} supprimé avec succès')
        
        return redirect('manage_agents')
    
    agents = User.objects.filter(groups__name='agents')
    return render(request, 'tickets/manage_agents.html', {'agents': agents})
