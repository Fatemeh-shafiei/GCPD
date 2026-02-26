from django.contrib import admin
from .models import Board, BoardItem, BoardItemConnection


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    list_display = ('title', 'case', 'detective', 'is_active', 'created_at', 'updated_at')
    list_filter = ('is_active', 'created_at', 'updated_at')
    search_fields = ('title', 'description', 'case__title')
    readonly_fields = ('detective', 'created_at', 'updated_at')
    
    def detective(self, obj):
        return obj.case.detective if obj.case else None
    detective.short_description = 'Detective'


class BoardItemInline(admin.TabularInline):
    model = BoardItem
    extra = 0
    fields = ('item_type', 'title', 'description', 'related_evidence', 'related_person')
    
    def get_readonly_fields(self, request, obj=None):
        return ('created_at', 'updated_at')


class BoardItemConnectionInline(admin.TabularInline):
    model = BoardItemConnection
    extra = 0
    fields = ('to_item', 'description')
    fk_name = 'from_item'


@admin.register(BoardItem)
class BoardItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'item_type', 'board', 'added_by', 'created_at')
    list_filter = ('item_type', 'board', 'created_at')
    search_fields = ('title', 'description', 'board__title')
    readonly_fields = ('created_at', 'updated_at')
    
    inlines = [BoardItemConnectionInline]


@admin.register(BoardItemConnection)
class BoardItemConnectionAdmin(admin.ModelAdmin):
    list_display = ('from_item', 'to_item', 'board', 'created_at')
    list_filter = ('board', 'created_at')
    search_fields = ('from_item__title', 'to_item__title', 'description')
    readonly_fields = ('created_at', 'updated_at')
