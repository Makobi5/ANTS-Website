(function () {
    CKEDITOR.plugins.add('captioninput', {
        init: function (editor) {
            editor.on('dialogDefinition', function (event) {
                if (event.data.name !== 'image2') {
                    return;
                }

                var definition = event.data.definition;
                var infoTab = definition.getContents('info');
                if (!infoTab || infoTab.get('captionText')) {
                    return;
                }

                infoTab.add({
                    type: 'text',
                    id: 'captionText',
                    label: 'Caption',
                    title: 'Visible text displayed beneath the image',
                    setup: function (widget) {
                        var figcaption = widget.parts.caption;
                        var caption = figcaption ? figcaption.getText().trim() : '';
                        this.setValue(caption.toLowerCase() === 'caption' ? '' : caption);
                    },
                    commit: function (widget) {
                        var caption = this.getValue().trim();
                        var target = widget;

                        window.setTimeout(function () {
                            if (!target || !target.element) {
                                return;
                            }

                            var figcaption = target.element.findOne('figcaption');
                            if (figcaption && caption) {
                                figcaption.setText(caption);
                            }
                        }, 0);
                    },
                }, 'hasCaption');
            });
        },
    });
})();
