(function() {
	angular
		.module('sentview.timeCharts')
		.controller('TimePanelController', TimePanelController);
	
	TimePanelController.$inject = ['sentimentData'];
	
	function TimePanelController(sentimentData) {
		sentimentData.loadSentiment()
			.then(
				null,
				function(error) {
					console.error('Failed to load sentiment data:', error);
					// Could display error message to user here
					// For example: vm.error = 'Unable to load sentiment data. Please try again later.';
				}
			);

		var vm = this;

		vm.timeSeries = sentimentData.timeSeries;
		vm.summary = sentimentData.summary;

	}
}());
