"""Vues de gestion des galeries du CMS."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from amee import uploads
from amee.access import area_required
from cms.forms import GalleryForm, GalleryVideoForm, PhotoForm
from cms import video_traitement
from cms.models import Gallery, Video, Photo


@area_required("bureau")
@area_required("bureau")
def gallery_list(request):
    galleries = Gallery.objects.all().order_by("-created_at")
    return render(request, "backoffice/cms/gallery/gallery_list.html", {"galleries": galleries})


@area_required("bureau")
@area_required("bureau")
def gallery_create(request):
    if request.method == "POST":
        form = GalleryForm(request.POST, request.FILES)
        if form.is_valid():
            gallery = form.save()
            messages.success(request, "Galerie créée. Ajoutez des photos maintenant.")
            return redirect("gallery_detail", pk=gallery.pk)
    else:
        form = GalleryForm()
    return render(request, "backoffice/cms/gallery/gallery_form.html", {"form": form})


@area_required("bureau")
@area_required("bureau")
def gallery_update(request, pk): # Changé slug -> pk
    gallery = get_object_or_404(Gallery, pk=pk) # Changé slug -> pk
    if request.method == 'POST':
        form = GalleryForm(request.POST, request.FILES, instance=gallery)
        if form.is_valid():
            form.save()
            messages.success(request, "La galerie a été mise à jour avec succès.")
            # CORRECTION : On redirige vers pk, pas slug
            return redirect('gallery_detail', pk=gallery.pk)
    else:
        form = GalleryForm(instance=gallery)
    
    return render(request, 'backoffice/cms/gallery/gallery_form.html', {
        'form': form,
        'gallery': gallery,
        'is_update': True
    })


@area_required("bureau")
@area_required("bureau")
def gallery_detail(request, pk):
    gallery = get_object_or_404(Gallery, pk=pk)
    # Alignement sur le related_name='photos'
    photos = gallery.photos.all()
    
    video_form = GalleryVideoForm()
    if request.method == 'POST' and request.POST.get('action') == 'video':
        video_form = GalleryVideoForm(request.POST, request.FILES)
        form = PhotoForm(initial={'gallery': gallery})
        if video_form.is_valid():
            video = video_form.save(commit=False)
            video.gallery = gallery
            video.ajoute_par = request.user
            video.save()
            if video.en_traitement:
                video_traitement.declencher_en_arriere_plan()
            messages.success(request, "Vidéo ajoutée." + (" Le fichier est en cours de conversion ; elle sera publiée dès qu'il est prêt." if video.en_traitement else ""))
            return redirect('gallery_detail', pk=gallery.pk)
    elif request.method == 'POST' and request.POST.get('action') == 'rattacher':
        # Range dans cette galerie une vidéo existante qui n'est dans aucune galerie
        existante = Video.objects.filter(gallery__isnull=True, pk=request.POST.get('video') or 0).first()
        if existante:
            existante.gallery = gallery
            existante.save(update_fields=['gallery'])
            messages.success(request, "Vidéo rangée dans la galerie.")
        else:
            messages.error(request, "Choisissez une vidéo à ranger dans la galerie.")
        return redirect('gallery_detail', pk=gallery.pk)
    elif request.method == 'POST':
        # On utilise PhotoForm pour l'ajout multiple de photos
        form = PhotoForm(request.POST, request.FILES)
        if form.is_valid():
            new_photos = form.cleaned_data.get('images') # Nom du champ dans PhotoForm
            if new_photos:
                for f in new_photos:
                    # Création des instances de Photo
                    Photo.objects.create(
                        gallery=gallery, 
                        image=f, 
                        title=f.name, # Utilise le nom du fichier par défaut
                        uploaded_by=request.user
                    )
                messages.success(request, f"{len(new_photos)} photos ajoutées.")
            return redirect('gallery_detail', pk=gallery.pk)
    else:
        form = PhotoForm(initial={'gallery': gallery})
    
    return render(request, 'backoffice/cms/gallery/gallery_detail.html', {
        'gallery': gallery,
        'photos': photos,
        'videos': gallery.videos.all(),
        'videos_libres': Video.objects.filter(gallery__isnull=True),
        'video_max_mb': uploads.max_mb(uploads.VIDEO),
        'video_conversion': video_traitement.traitement_actif(),
        'video_form': video_form,
        'photo_form': form # On passe le formulaire de photo au template
    })


@area_required("bureau")
def gallery_video_couverture(request, pk):
    """Définit (ou retire) la vidéo de couverture de la galerie."""
    video = get_object_or_404(Video, pk=pk)
    if request.method == 'POST':
        video.est_couverture = not video.est_couverture
        video.save(update_fields=['est_couverture'])
        messages.success(request, "Cette vidéo est la couverture de la galerie." if video.est_couverture else "Couverture vidéo retirée.")
    return redirect('gallery_detail', pk=video.gallery_id)


@area_required("bureau")
def gallery_video_detacher(request, pk):
    """Sort la vidéo de la galerie sans la supprimer : elle reste publiée comme vidéo seule."""
    video = get_object_or_404(Video, pk=pk)
    gallery_pk = video.gallery_id
    if request.method == 'POST' and gallery_pk:
        video.gallery = None
        video.est_couverture = False
        video.save(update_fields=['gallery', 'est_couverture'])
        messages.success(request, "Vidéo sortie de la galerie ; elle reste disponible dans « Vidéos ».")
    return redirect('gallery_detail', pk=gallery_pk) if gallery_pk else redirect('bo_videos_list')


@area_required("bureau")
def gallery_video_delete(request, pk):
    video = get_object_or_404(Video, pk=pk)
    gallery_pk = video.gallery_id
    if request.method == 'POST':
        video.supprimer(par=request.user)
        messages.success(request, "Vidéo retirée de la galerie (placée dans la corbeille).")
    return redirect('gallery_detail', pk=gallery_pk)


@area_required("bureau")
@area_required("bureau")
def gallery_photo_delete(request, pk):
    photo = get_object_or_404(Photo, pk=pk)
    # On récupère le PK de la galerie au lieu du slug
    gallery_id = photo.gallery.pk if photo.gallery else None
    
    if request.method == 'POST':
        photo.supprimer(par=request.user)
        messages.success(request, "La photo a été supprimée.")
        
    if gallery_id:
        # CORRECTION ICI : pk au lieu de slug
        return redirect('gallery_detail', pk=gallery_id)
    return redirect('gallery_list')

@area_required("bureau")
@area_required("bureau")
def gallery_delete(request, pk):
    gallery = get_object_or_404(Gallery, pk=pk)
    if request.method == 'POST':
        gallery.supprimer(par=request.user)
        messages.success(request, "La galerie a été supprimée.")
        return redirect('gallery_list')
    return render(request, 'backoffice/cms/gallery/gallery_confirm_delete.html', {'gallery': gallery})

@area_required("bureau")
@area_required("bureau")
def gallery_image_delete(request, pk):
    # Alignement sur le modèle Photo
    photo = get_object_or_404(Photo, pk=pk)
    gallery_pk = photo.gallery.pk if photo.gallery else None
    if request.method == 'POST':
        photo.supprimer(par=request.user)
        messages.success(request, "Photo supprimée.")
    
    if gallery_pk:
        return redirect('gallery_detail', pk=gallery_pk)
    return redirect('gallery_list')
